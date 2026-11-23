"""Bounded source extraction and scientific-concept crosswalk coverage (synthetic sources)."""
import csv
import json
from pathlib import Path
import shutil
import tempfile
import unittest
import zipfile

from tooling.discover import PRIVATE
from tooling.geographic_crosswalk import build, decisions
from tooling.geography_io import Limits, digest


class SourceExtractionTests(unittest.TestCase):
    def setUp(self):
        PRIVATE.mkdir(parents=True,exist_ok=True)
        self.root=Path(tempfile.mkdtemp(prefix='test-extract-',dir=PRIVATE))
        self.archive=self.root/'delivery.zip'
        with zipfile.ZipFile(self.archive,'w') as archive:
            archive.writestr('observations.txt','header\nrow\n')
            archive.writestr('sampling.txt','header\nrow\n')
            archive.writestr('citation.txt','cite\n')
            archive.writestr('../escape.txt','bad\n')
    def tearDown(self):shutil.rmtree(self.root)
    def limits(self,**kw):return Limits(disk_reserve_bytes=1,**{'max_input_bytes':10_000,**kw})
    def test_only_named_members_are_written_with_hashes(self):
        from tooling.geographic_sources import extract
        result=extract(self.archive,self.root/'out',['observations.txt','citation.txt'],self.limits())
        self.assertEqual(sorted(result),['citation.txt','observations.txt'])
        written=sorted(p.name for p in (self.root/'out').iterdir())
        self.assertEqual(written,['citation.txt','observations.txt'])
        self.assertEqual(result['observations.txt']['sha256'],digest(self.root/'out/observations.txt'))
        self.assertEqual(result['observations.txt']['bytes'],len('header\nrow\n'))
        with self.assertRaisesRegex(ValueError,'already exists'):
            extract(self.archive,self.root/'out',['observations.txt'],self.limits())
    def test_path_member_absent_and_ceiling_fail_closed(self):
        from tooling.geographic_sources import extract
        with self.assertRaisesRegex(ValueError,'must not contain a path'):
            extract(self.archive,self.root/'a',['../escape.txt'],self.limits())
        with self.assertRaisesRegex(ValueError,'absent'):
            extract(self.archive,self.root/'b',['missing.txt'],self.limits())
        with self.assertRaisesRegex(ValueError,'outside the input ceiling'):
            extract(self.archive,self.root/'c',['observations.txt'],self.limits(max_input_bytes=5))
        self.assertFalse((self.root/'c').exists() and any((self.root/'c').iterdir()))


class CrosswalkTests(unittest.TestCase):
    def setUp(self):
        PRIVATE.mkdir(parents=True,exist_ok=True)
        self.root=Path(tempfile.mkdtemp(prefix='test-crosswalk-',dir=PRIVATE))
        header=['GLOBAL UNIQUE IDENTIFIER','COMMON NAME','SCIENTIFIC NAME','CATEGORY','SAMPLING EVENT IDENTIFIER','OBSERVATION COUNT','APPROVED','']
        rows=[['U1','Northern Cardinal','Cardinalis cardinalis','species','S1','1','1',''],
              ['U2','Northern Cardinal','Cardinalis cardinalis','issf','S1','1','1',''],
              ['U3','Mallard','Anas platyrhynchos','issf','S2','1','1',''],
              ['U4','duck sp.','Anas sp.','spuh','S2','1','1',''],
              ['U5','American Black Duck x Mallard','Anas rubripes x platyrhynchos','hybrid','S3','1','1',''],
              ['U6','Domestic goose','Anser domesticus','domestic','S4','1','1',''],
              ['U7','Unreviewed Bird','Fictitia avis','species','S5','1','1','']]
        self.ebd=self.root/'ebd.txt'
        with self.ebd.open('w',newline='') as stream:
            writer=csv.writer(stream,delimiter='\t');writer.writerow(header);writer.writerows(rows)
        self.taxonomy=self.root/'taxonomy.json'
        self.taxonomy.write_text(json.dumps([
            {'sciName':'Cardinalis cardinalis','comName':'Northern Cardinal','speciesCode':'norcar','category':'species'},
            {'sciName':'Anas platyrhynchos','comName':'Mallard','speciesCode':'mallar3','category':'species'}]))
    def tearDown(self):shutil.rmtree(self.root)
    def limits(self):return Limits(disk_reserve_bytes=1,max_input_bytes=10_000_000,memory_mb=256,max_spill_bytes=100_000_000)
    def run_build(self,output='crosswalk.csv'):
        return build(self.ebd,self.taxonomy,self.root/output,self.root/(output+'.json'),
                     taxonomy_version='2026',limits=self.limits())
    def test_decisions_are_exact_and_conservative(self):
        report=self.run_build()
        with (self.root/'crosswalk.csv').open() as stream:
            rows={r['scientific_name']:r for r in csv.DictReader(stream)}
        self.assertEqual(rows['Cardinalis cardinalis']['decision'],'accepted')
        self.assertEqual(rows['Cardinalis cardinalis']['species_code'],'norcar')
        self.assertEqual(rows['Anas platyrhynchos']['species_code'],'mallar3')
        self.assertEqual(rows['Anas sp.']['decision'],'unresolved')
        self.assertEqual(rows['Anas rubripes x platyrhynchos']['decision'],'unresolved')
        self.assertEqual(rows['Anser domesticus']['decision'],'excluded')
        self.assertEqual(rows['Fictitia avis']['decision'],'unresolved')
        self.assertEqual(report['source_metrics'],{'distinct_name_category_pairs':7,'observation_rows':7})
        self.assertEqual(report['decision_counts'],{'accepted':3,'unresolved':3,'excluded':1})
        self.assertIn('Fictitia avis',report['held_names'])
    def test_infraspecific_roll_up_and_immutability(self):
        rows=decisions([{'scientific_name':'Anas platyrhynchos diazi','common_name':'Mexican Duck','category':'issf'}],
                       {'Anas platyrhynchos':{'species_code':'mallar3','common_name':'Mallard'}},'2026')
        self.assertEqual(rows[0]['decision'],'accepted');self.assertEqual(rows[0]['species_code'],'mallar3')
        self.run_build()
        with self.assertRaisesRegex(ValueError,'already exists'):self.run_build()
    def test_domestic_and_ambiguous_categories_never_promote_to_species(self):
        taxonomy={'Cairina moschata':{'species_code':'musduc','common_name':'Muscovy Duck'},
                  'Anas platyrhynchos':{'species_code':'mallar3','common_name':'Mallard'}}
        rows=decisions([{'scientific_name':'Cairina moschata','common_name':'Muscovy Duck','category':'domestic'},
                        {'scientific_name':'Anas platyrhynchos','common_name':'Mallard','category':'slash'}],
                       taxonomy,'2026')
        self.assertEqual([r['decision'] for r in rows],['unresolved','accepted'])
        self.assertEqual(rows[0]['species_code'],'')
        self.assertIn('share the published species row',rows[1]['rationale'])
    def test_mixed_wild_and_domestic_reporting_keeps_species_row(self):
        taxonomy={'Cairina moschata':{'species_code':'musduc','common_name':'Muscovy Duck'}}
        rows=decisions([{'scientific_name':'Cairina moschata','common_name':'Muscovy Duck','category':'species'},
                        {'scientific_name':'Cairina moschata','common_name':'Muscovy Duck','category':'domestic'}],
                       taxonomy,'2026')
        by_category={r['source_category']:r for r in rows}
        self.assertEqual(by_category['species']['decision'],'accepted')
        self.assertEqual(by_category['species']['species_code'],'musduc')
        self.assertEqual(by_category['domestic']['decision'],'excluded')
    def test_feral_only_species_keeps_its_published_row(self):
        taxonomy={'Columba livia':{'species_code':'rocpig','common_name':'Rock Pigeon'}}
        rows=decisions([{'scientific_name':'Columba livia','common_name':'Rock Pigeon','category':'domestic'}],taxonomy,'2026')
        self.assertEqual(rows[0]['decision'],'accepted')
        self.assertEqual(rows[0]['species_code'],'rocpig')
    def test_duplicate_taxonomy_and_missing_columns_fail(self):
        self.taxonomy.write_text(json.dumps([
            {'sciName':'Cardinalis cardinalis','speciesCode':'norcar'},
            {'sciName':'Cardinalis cardinalis','speciesCode':'norca2'}]))
        with self.assertRaisesRegex(ValueError,'Duplicate scientific name'):self.run_build()
        self.taxonomy.write_text(json.dumps([{'sciName':'Cardinalis cardinalis','speciesCode':'norcar'}]))
        self.ebd.write_text('SCIENTIFIC NAME\tCOMMON NAME\nCardinalis cardinalis\tNorthern Cardinal\n')
        with self.assertRaisesRegex(ValueError,'header missing'):self.run_build('second.csv')


if __name__=='__main__':unittest.main()
