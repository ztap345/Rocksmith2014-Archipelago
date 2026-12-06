"""Native wheel extraction and real worker regressions, without game assets."""
import asyncio
import json
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from worlds.rocksmith.client.catalog_scan import scan_catalog, CatalogScanError
from worlds.rocksmith.client.catalog_reader import manifest_records
from worlds.rocksmith.client.scanner_bundle import bundle_manifest, prepare_bundle


class ManifestTests(unittest.TestCase):
    def test_optional_fields_and_entry_id_fallback(self):
        identity = 'A' * 32
        rows = list(manifest_records({'entries': {identity: {'attributes': {'songkey': 'test'}}}}, 'a', 'm'))
        self.assertEqual(rows[0]['persistent_id'], identity)
        self.assertIsNone(rows[0]['song_length_s'])
        self.assertIsNone(rows[0]['path_lead'])

    def test_inconsistent_id_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'inconsistent'):
            list(manifest_records({'Entries': {'A' * 32: {'Attributes': {'SongKey': 'x', 'PersistentID': 'B' * 32}}}}, 'a', 'm'))


@unittest.skipUnless(sys.platform == 'win32' and sys.version_info[:2] == (3, 13) and struct.calcsize('P') == 8,
                     'Bundled native scanner targets Windows x64 Python 3.13')
class BundleTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.bundle = prepare_bundle(self.root / 'cache')

    async def test_validated_cache_reuse_and_damaged_file_repair(self):
        module = self.bundle / 'rsrtools/files/welder.py'
        original = module.read_bytes()
        timestamp = module.stat().st_mtime_ns
        self.assertEqual(prepare_bundle(self.root / 'cache'), self.bundle)
        self.assertEqual(module.stat().st_mtime_ns, timestamp)
        module.write_bytes(b'damaged')
        repaired = prepare_bundle(self.root / 'cache')
        self.assertEqual((repaired / 'rsrtools/files/welder.py').read_bytes(), original)
        self.assertEqual(len(list(self.bundle.parent.glob('*.damaged-*'))), 1)
        self.assertFalse(list(self.bundle.parent.glob('.extract-*')))

    async def test_corrupt_wheel_never_publishes_cache(self):
        from worlds.rocksmith.client import scanner_bundle
        resources = self.root / 'bad'
        vendor = resources / 'scanner_vendor'
        vendor.mkdir(parents=True)
        manifest, _ = bundle_manifest()
        wheel = manifest['wheels'][0]
        (vendor / wheel['filename']).write_bytes(b'corrupt')
        with patch.object(scanner_bundle, 'files', return_value=resources), \
                patch.object(scanner_bundle, 'bundle_manifest', return_value=(manifest, 'bad')), \
                self.assertRaisesRegex(RuntimeError, 'damaged'):
            prepare_bundle(self.root / 'bad-cache')
        self.assertFalse((self.root / 'bad-cache/scanner/bad').exists())
        self.assertFalse(list((self.root / 'bad-cache/scanner').glob('.extract-*')))

    async def test_real_encrypted_archive_offline_and_truncated_archive_rejection(self):
        game = self.root / 'game & directory'
        game.mkdir()
        (game / 'Rocksmith2014.exe').touch()
        # Construct a small encrypted PSARC independently of Welder's writer.
        script = r'''
import hashlib,json,pathlib,struct,sys,zlib
sys.path.insert(0,sys.argv[1])
from Crypto.Cipher import AES
root=pathlib.Path(sys.argv[2])
identity='A'*32
names=['manifests/test/lead.json','audio/windows/unused.wem','toolkit.version']
record={'SongKey':'fixture','PersistentID':identity,'SongName':'Fixture','ArtistName':'Tester','ArrangementType':0,'SongLength':38.127,'Tuning':{f'string{i}':-1 for i in range(6)},'CentOffset':84.0,'ArrangementProperties':{'pathLead':1,'routeMask':1}}
toolkit=b'\xff' if len(sys.argv)>3 else b'Package Author: Tester\r\n'
contents=['\n'.join(names).encode(),json.dumps({'Entries':{identity:{'Attributes':record}}}).encode(),b'unused audio',toolkit]
compressed=[zlib.compress(x) for x in contents]
header_size=32+30*len(contents)+2*len(contents)
offset=header_size
toc=b''
for i,(raw,data) in enumerate(zip(contents,compressed)):
    toc+=bytes(16)+struct.pack('>I',i)+len(raw).to_bytes(5,'big')+offset.to_bytes(5,'big')
    offset+=len(data)
toc+=b''.join(struct.pack('>H',len(x)) for x in compressed)
key=bytes.fromhex('C53DB23870A1A2F71CAE64061FDD0E1157309DC85204D4C5BFDF25090DF2572C')
iv=bytes.fromhex('E915AA018FEF71FC508132E4BB4CEB42')
padded=toc+b'\x00'*((-len(toc))%16)
encrypted=AES.new(key,AES.MODE_CFB,iv=iv,segment_size=128).encrypt(padded)[:len(toc)]
header=struct.pack('>4s4s4sIIIII',b'PSAR',b'\x00\x01\x00\x04',b'zlib',header_size,30,len(contents),65536,4)
(root/'songs.psarc').write_bytes(header+encrypted+b''.join(compressed))
'''
        subprocess.run([sys.executable, '-S', '-c', script, str(self.bundle), str(game)], check=True,
                       capture_output=True, text=True)
        output = self.root / 'catalog.json'
        progress = []
        with patch('Utils.cache_path', return_value=str(self.root / 'cache')):
            await scan_catalog(game, output, progress.append, deny_network=True)
            result = json.loads(output.read_text())
            self.assertTrue(result['complete'])
            self.assertEqual(len(result['arrangements']), 1)
            self.assertEqual(result['arrangements'][0]['song_length_s'], 38.127)
            self.assertEqual(result['arrangements'][0]['tuning'], [-1]*6)
            self.assertEqual(result['arrangements'][0]['cent_offset'], 84.0)
            self.assertEqual(result['source']['archives'][0]['package_author'], ' Tester')
            self.assertIn('Offline validation: worker socket access blocked', progress)
            subprocess.run([sys.executable, '-S', '-c', script, str(self.bundle), str(game), 'bad-toolkit'],
                           check=True, capture_output=True, text=True)
            await scan_catalog(game, output, deny_network=True)
            self.assertIsNone(json.loads(output.read_text())['source']['archives'][0]['package_author'])
            before = output.read_bytes()
            (game / 'songs.psarc').write_bytes(b'PSAR truncated')
            with self.assertRaisesRegex(CatalogScanError, 'incomplete'):
                await scan_catalog(game, output, deny_network=True)
            self.assertEqual(output.read_bytes(), before)
        self.assertNotIn('Crypto', sys.modules)
        self.assertNotIn('rsrtools', sys.modules)
