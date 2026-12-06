"""Combined first-join path, variant and tuning policies."""
from copy import deepcopy
import itertools
import unittest
from test.general import setup_multiworld
from test_catalog import record
from test_assignments import assignment_data, IDENTITY
from worlds.rocksmith import RocksmithWorld
from worlds.rocksmith.options import AllowedPaths, AllowedVariants
from worlds.rocksmith.policies import PATHS, VARIANTS
from worlds.rocksmith.client.catalog import Catalog
from worlds.rocksmith.client.client import validate_slot_data
from worlds.rocksmith.client.assignments import AssignmentError, build_mapping, validate_mapping, local_issues


def fixture():
    rows=[]
    for path,variant,family in itertools.product(sorted(PATHS), sorted(VARIANTS), ('standard','drop','other')):
        flags={'lead':(1,1,0,0),'rhythm':(2,0,1,0),'bass':(4,0,0,1)}[path]
        vector={'standard':[0]*6,'drop':[-2,0,0,0,0,0],'other':[-2,0,-2,0,-2,-2]}[family]
        rows.append(record(persistent_id=f'{len(rows)+1:032X}', arrangement_name='Combo',
                           route_mask=flags[0],path_lead=flags[1],path_rhythm=flags[2],path_bass=flags[3],
                           represent=None if variant=='unknown' else int(variant=='primary'),
                           bonus=None if variant=='unknown' else int(variant=='bonus'),tuning=vector))
    return Catalog.from_dict({'schema_version':1,'complete':True,'arrangements':rows})


def config(paths=None,variants=None,tuning='all',count=1):
    return {**assignment_data(count),'schema_version':3,'allowed_paths':sorted(PATHS if paths is None else paths),
            'allowed_variants':sorted(VARIANTS if variants is None else variants),'tuning_filter':tuning}


class ArrangementPolicyTests(unittest.TestCase):
    def test_lead_only_and_every_nonempty_path_variant_combination(self):
        catalog=fixture()
        for path_count in range(1,4):
            for paths in itertools.combinations(sorted(PATHS),path_count):
                for variant_count in range(1,5):
                    for variants in itertools.combinations(sorted(VARIANTS),variant_count):
                        for tuning in ('all','standard_only','standard_and_drop_only'):
                            expected={r.persistent_id for r in catalog.records if r.route.lower() in paths
                                      and r.variant in variants and (tuning=='all' or r.tuning_family=='standard'
                                      or (tuning=='standard_and_drop_only' and r.tuning_family=='drop'))}
                            data=config(paths,variants,tuning,len(expected))
                            with self.subTest(paths=paths,variants=variants,tuning=tuning):
                                mapping=build_mapping(catalog,data,IDENTITY)
                                self.assertEqual({r['persistent_id'] for r in mapping['assignments']},expected)
                                self.assertEqual(local_issues(mapping,catalog),{})
                                self.assertEqual(validate_mapping(mapping,data,IDENTITY),mapping)

    def test_defaults_preserve_existing_pool_and_order(self):
        catalog=fixture()
        new=config(count=len(catalog.records))
        old={k:v for k,v in new.items() if k not in ('allowed_paths','allowed_variants')}
        old['schema_version']=2
        a,b=build_mapping(catalog,new,IDENTITY),build_mapping(catalog,old,IDENTITY)
        self.assertEqual(a['assignments'],b['assignments'])
        self.assertNotIn('allowed_variants',b)
        self.assertEqual(validate_slot_data(old),old)

    def test_empty_invalid_and_missing_filters_fail_closed(self):
        for name in ('allowed_paths','allowed_variants'):
            for value in ([],['invalid'],[False],None,'lead'):
                data={**config(),name:value}
                with self.subTest(name=name,value=value), self.assertRaises(ValueError):
                    validate_slot_data(data)
                with self.assertRaises(AssignmentError):
                    build_mapping(fixture(),data,IDENTITY)
            data=config(); del data[name]
            with self.assertRaises(ValueError): validate_slot_data(data)
            with self.assertRaises(AssignmentError): build_mapping(fixture(),data,IDENTITY)
        for schema in (1,2):
            data={**config(['lead'],['primary']),'schema_version':schema}
            with self.assertRaises(ValueError): validate_slot_data(data)

    def test_yaml_names_and_canonical_generated_slot_data(self):
        self.assertEqual(AllowedPaths.from_any(['Lead','BASS']).value,{'lead','bass'})
        self.assertEqual(AllowedVariants.from_any(['Primary','BONUS']).value,{'primary','bonus'})
        for cls in (AllowedPaths,AllowedVariants):
            for value in ([],['wrong'],[False],[['lead']]):
                with self.subTest(cls=cls,value=value), self.assertRaises(ValueError): cls.from_any(value)
        world=setup_multiworld(RocksmithWorld,seed=12345,
                              options={'allowed_paths':['lead'],'allowed_variants':['primary']}).worlds[1]
        data=world.fill_slot_data()
        self.assertEqual(data['schema_version'],3)
        self.assertEqual(data['allowed_paths'],['lead'])
        self.assertEqual(data['allowed_variants'],['primary'])
        self.assertEqual(validate_slot_data(data),data)

    def test_filter_intersection_and_exclusions_cannot_save_partial_mapping(self):
        catalog=fixture()
        data=config(['lead'],['primary'],'standard_only',2)
        with self.assertRaisesRegex(AssignmentError,'No partial assignment'): build_mapping(catalog,data,IDENTITY)
        data=config(['lead'],['primary'],'standard_only')
        only=build_mapping(catalog,data,IDENTITY)['assignments'][0]['persistent_id']
        data['excluded_arrangement_ids']=[only]
        with self.assertRaises(AssignmentError): build_mapping(catalog,data,IDENTITY)
        data['excluded_arrangement_ids']=[]
        data['excluded_song_keys']=['Skid18an']
        with self.assertRaises(AssignmentError): build_mapping(catalog,data,IDENTITY)

    def test_stored_mapping_and_policy_cannot_bypass_restrictions(self):
        data=config(['lead'],['primary'])
        mapping=build_mapping(fixture(),data,IDENTITY)
        for field,value in (('route','Bass'),('variant','alternate'),('variant','unknown')):
            bad=deepcopy(mapping); bad['assignments'][0][field]=value
            with self.assertRaises(AssignmentError): validate_mapping(bad,data,IDENTITY)
        bad=deepcopy(mapping); bad['allowed_variants']=sorted(VARIANTS)
        with self.assertRaises(AssignmentError): validate_mapping(bad,data,IDENTITY)
        for field,value in (('allowed_paths',['rhythm']),('allowed_variants',['alternate'])):
            with self.assertRaises(AssignmentError): validate_mapping(mapping,{**data,field:value},IDENTITY)

    def test_changed_local_variant_blocks_filtered_mapping_without_reroll(self):
        catalog=fixture()
        data=config(['lead'],['primary'])
        mapping=build_mapping(catalog,data,IDENTITY)
        assigned=mapping['assignments'][0]
        rows=[r.to_dict() for r in catalog.records]
        for row in rows:
            if row['persistent_id']==assigned['persistent_id']: row['represent']=0
        changed=Catalog.from_dict({'schema_version':1,'complete':True,'arrangements':rows})
        self.assertIn(assigned['location_id'],local_issues(mapping,changed))
        self.assertEqual(validate_mapping(mapping,data,IDENTITY),mapping)
        all_data=config(['lead'])
        all_mapping=build_mapping(catalog,all_data,IDENTITY)
        self.assertEqual(local_issues(all_mapping,changed),{})
