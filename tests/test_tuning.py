"""Tuning families, room policies, persistence and catalog compatibility."""
from copy import deepcopy
import json
import unittest

from test.general import setup_multiworld
from worlds.rocksmith import RocksmithWorld
from worlds.rocksmith.options import TuningFilter
from worlds.rocksmith.client.catalog import Arrangement, Catalog, CatalogError
from worlds.rocksmith.client.catalog_reader import manifest_records
from worlds.rocksmith.client.client import validate_slot_data
from worlds.rocksmith.client.assignments import AssignmentError, build_mapping, validate_mapping, local_issues, digest
from test_catalog import record
from test_assignments import assignment_data, IDENTITY


def pool():
    vectors = [(0,)*6, (-1,)*6, (-2,0,0,0,0,0), (-4,-2,-2,-2,-2,-2),
               (-2,0,0,0,-2,-2), None, (0,0,0,0,7,-11), (-2,0,0,0,7,-11)]
    return Catalog.from_dict({'schema_version':1, 'complete':True, 'arrangements':[
        record(persistent_id=f'{i:032X}', tuning=list(vector) if vector is not None else None,
               route_mask=4 if i>=7 else 1, path_lead=0 if i>=7 else 1, path_bass=1 if i>=7 else 0)
        for i, vector in enumerate(vectors,1)]})


def policy_data(policy, count):
    return {**assignment_data(count), 'schema_version':2, 'tuning_filter':policy}


class TuningTests(unittest.TestCase):
    def test_standard_drop_and_other_guitar_families(self):
        for vector, family in [((0,)*6,'standard'), ((-1,)*6,'standard'), ((-12,)*6,'standard'),
                               ((2,)*6,'standard'), ((-2,0,0,0,0,0),'drop'),
                               ((-4,-2,-2,-2,-2,-2),'drop'), ((-2,0,0,0,-2,-2),'other'),
                               ((-2,-2,0,0,0,-2),'other')]:
            with self.subTest(vector=vector):
                self.assertEqual(Arrangement.from_dict(record(tuning=list(vector))).tuning_family, family)

    def test_bass_uses_four_active_strings(self):
        for vector, family in [((0,0,0,0,5,12),'standard'), ((-1,-1,-1,-1,None,None),'standard'),
                               ((-2,0,0,0,None,None),'drop'), ((-2,0,-2,0,0,0),'other')]:
            with self.subTest(vector=vector):
                row=record(route_mask=4,path_lead=0,path_bass=1,tuning=list(vector))
                self.assertEqual(Arrangement.from_dict(row).tuning_family,family)

    def test_unknown_and_malformed_metadata(self):
        for tuning in (None,[0,0,0,None,0,0]):
            self.assertEqual(Arrangement.from_dict(record(tuning=tuning)).tuning_family,'unknown')
        for tuning in ([0]*4,[0]*7,[True]*6,['0']*6,{}):
            with self.subTest(tuning=tuning), self.assertRaises(CatalogError):
                Arrangement.from_dict(record(tuning=tuning))
        for cents in (True,float('nan'),float('inf'),'0',10**1000):
            with self.subTest(cents=cents), self.assertRaises(CatalogError):
                Arrangement.from_dict(record(cent_offset=cents))

    def test_metadata_round_trip_and_pitch_calibration_not_filtered(self):
        original=Arrangement.from_dict(record(tuning=[-1]*6,cent_offset=84.0))
        data=json.loads(json.dumps(original.to_dict()))
        self.assertEqual(Arrangement.from_dict(data),original)
        self.assertEqual(original.tuning_family,'standard')
        data['tuning_family']='drop'  # Derived labels never override offsets.
        self.assertEqual(Arrangement.from_dict(data).tuning_family,'standard')

    def test_reader_extracts_raw_offsets_case_insensitively(self):
        identity='A'*32
        document={'Entries':{identity:{'Attributes':{'SongKey':'song', 'Tuning':
                  {f'String{i}':-2 for i in range(6)},'CentOffset':-12.5}}}}
        row=list(manifest_records(document,'a','m'))[0]
        self.assertEqual(row['tuning'],[-2]*6)
        self.assertEqual(row['cent_offset'],-12.5)

    def test_each_policy_filters_arrangements_before_assignment(self):
        for policy, ids in [('all',set(range(1,9))),('standard_only',{1,2,7}),
                            ('standard_and_drop_only',{1,2,3,4,7,8})]:
            data=policy_data(policy,len(ids))
            mapping=build_mapping(pool(),data,IDENTITY)
            self.assertEqual({int(row['persistent_id'],16) for row in mapping['assignments']},ids)
            self.assertEqual(mapping,build_mapping(Catalog(tuple(reversed(pool().records)),True),data,IDENTITY))
            self.assertEqual(local_issues(mapping,pool()),{})
            self.assertEqual(validate_mapping(mapping,data,IDENTITY),mapping)

    def test_unknown_old_catalog_requires_rescan_for_restrictive_policy(self):
        old=Catalog.from_dict({'schema_version':1,'complete':True,'arrangements':[record()]})
        self.assertEqual(len(build_mapping(old,policy_data('all',1),IDENTITY)['assignments']),1)
        with self.assertRaisesRegex(AssignmentError,'rescan'):
            build_mapping(old,policy_data('standard_only',1),IDENTITY)

    def test_all_does_not_require_tuning_metadata_on_catalog_reload(self):
        mapping=build_mapping(pool(),policy_data('all',8),IDENTITY)
        self.assertTrue(all(row['tuning'] is None for row in mapping['assignments']))
        rows=[row.to_dict() for row in pool().records]
        for row in rows:
            row.pop('tuning')
        old=Catalog.from_dict({'schema_version':1,'complete':True,'arrangements':rows})
        self.assertEqual(local_issues(mapping,old),{})

    def test_insufficient_filtered_pool_cannot_save_partial_assignment(self):
        with self.assertRaisesRegex(AssignmentError,'No partial assignment'):
            build_mapping(pool(),policy_data('standard_only',4),IDENTITY)

    def test_stored_mapping_rejects_disallowed_unknown_or_changed_tuning(self):
        data=policy_data('standard_only',1)
        mapping=build_mapping(pool(),data,IDENTITY)
        for tuning in ([-2,0,0,0,0,0],None,[False]*6):
            changed=deepcopy(mapping)
            changed['assignments'][0]['tuning']=tuning
            with self.subTest(tuning=tuning), self.assertRaises(AssignmentError):
                validate_mapping(changed,data,IDENTITY)
        row=mapping['assignments'][0]
        changed_records=[record(persistent_id=row['persistent_id'],route_mask=4 if row['route']=='Bass' else 1,
                                path_lead=0 if row['route']=='Bass' else 1,path_bass=1 if row['route']=='Bass' else 0,
                                tuning=[-2]*6)]
        changed=Catalog.from_dict({'schema_version':1,'complete':True,'arrangements':changed_records})
        self.assertIn(row['location_id'],local_issues(mapping,changed))
        self.assertEqual(validate_mapping(mapping,data,IDENTITY),mapping)
        self.assertEqual(digest(mapping),digest(validate_mapping(mapping,data,IDENTITY)))
        with self.assertRaises(AssignmentError):
            validate_mapping(mapping,{**data,'tuning_filter':'all'},IDENTITY)

    def test_legacy_room_input_and_mapping_remain_unchanged(self):
        data=assignment_data(1)
        self.assertEqual(validate_slot_data(data),data)
        self.assertNotIn('tuning_filter',validate_slot_data(data))
        first=build_mapping(pool(),data,IDENTITY)
        self.assertNotIn('tuning',first['assignments'][0])
        raw=[row.to_dict() for row in pool().records]
        for row in raw:
            row.pop('tuning'); row.pop('cent_offset')
        old=Catalog.from_dict({'schema_version':1,'complete':True,'arrangements':raw})
        self.assertEqual(build_mapping(old,data,IDENTITY),first)
        self.assertEqual(local_issues(first,old),{})

    def test_yaml_options_generate_valid_versioned_slot_data(self):
        for policy in ('all','standard_only','standard_and_drop_only'):
            option=TuningFilter.from_any(policy)
            self.assertEqual(option.current_key,policy)
            world=setup_multiworld(RocksmithWorld,seed=12345,options={'tuning_filter':policy}).worlds[1]
            data=world.fill_slot_data()
            self.assertEqual(data['schema_version'],4)
            self.assertEqual(data['tuning_filter'],policy)
            self.assertEqual(validate_slot_data(data),data)
        with self.assertRaises(Exception):
            TuningFilter.from_any('drop_only')

    def test_invalid_or_missing_policy_cannot_be_ignored(self):
        data=policy_data('standard_only',1)
        for changed in ({**data,'tuning_filter':None},{**data,'tuning_filter':False},
                        {**data,'tuning_filter':'drop_only'}, {**data,'schema_version':1}):
            with self.subTest(data=changed), self.assertRaises(ValueError):
                validate_slot_data(changed)
            with self.assertRaises(AssignmentError):
                build_mapping(pool(),changed,IDENTITY)
        del data['tuning_filter']
        with self.assertRaises(ValueError):
            validate_slot_data(data)
