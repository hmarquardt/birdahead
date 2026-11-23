"""Deterministic scientific-concept crosswalk for a pinned real EBD snapshot.

No common-name-only inference and no split/lump guesswork. A source name is accepted only
by exact scientific-name agreement with the pinned eBird taxonomy; an infraspecific record
rolls up to an exactly matching species parent; species-group (spuh), slash and hybrid
concepts stay unresolved; domestic concepts are excluded. The crosswalk itself and its
per-name evidence remain private; only aggregate decision counts may be published.
"""
from __future__ import annotations
import argparse,csv,json,re
from pathlib import Path

import duckdb

from tooling.discover import PRIVATE,save
from tooling.geographic_engine import sql_string
from tooling.geography_io import Limits,digest,private_path

CROSSWALK='birdahead-crosswalk-v1'
FIELDS=['scientific_name','common_name','source_category','species_code','decision','rationale']
INFRASPECIFIC={'issf','form','intergrade','morph'}
AMBIGUOUS={'spuh','slash','hybrid','hybrid-parent'}
EXCLUDED={'domestic'}
SOURCE_SPECIES_CATEGORIES={'species'}
CODE=re.compile(r'^[A-Za-z0-9][A-Za-z0-9_-]{0,95}$')


def source_taxa(ebd,limits):
    """Distinct (scientific name, common name, category) with a bounded real-file scan."""
    with ebd.open(encoding='utf-8-sig',newline='') as stream:
        header=next(csv.reader(stream,delimiter='\t'))
    header=[name if name else f'_unnamed_{index}' for index,name in enumerate(header)]
    required=['SCIENTIFIC NAME','COMMON NAME','CATEGORY']
    if len(header)!=len(set(header)) or set(required)-set(header):
        raise ValueError('EBD header missing/duplicate required columns')
    if ebd.stat().st_size>limits.max_input_bytes:
        raise ValueError('EBD exceeds the measured input ceiling')
    columns=', '.join(f"{sql_string(name)}: 'VARCHAR'" for name in header)
    limits.check_disk(ebd.parent,limits.max_spill_bytes)
    db=duckdb.connect()
    try:
        db.execute(f"SET memory_limit='{limits.memory_mb}MB'");db.execute(f'SET threads={limits.threads}')
        db.execute('SET temp_directory=?',[str(private_path(ebd.parent/'crosswalk-spill'))])
        db.execute(f"SET max_temp_directory_size='{limits.max_spill_bytes}B'")
        db.execute(f'''CREATE VIEW raw AS SELECT "SCIENTIFIC NAME" scientific_name,"COMMON NAME" common_name,
            "CATEGORY" category FROM read_csv({sql_string(ebd)},delim='\t',header=true,
            columns={{{columns}}},quote='',escape='',strict_mode=true)''')
        db.execute('''CREATE TABLE taxa AS SELECT scientific_name,common_name,category,count(*) observations
            FROM raw GROUP BY 1,2,3''')
        metrics=db.execute('SELECT count(*),sum(observations) FROM taxa').fetchone()
        rows=[{'scientific_name':r[0],'common_name':r[1],'category':r[2],'observations':r[3]}
              for r in db.execute('SELECT * FROM taxa ORDER BY scientific_name,category').fetchall()]
        return rows,{'distinct_name_category_pairs':metrics[0],'observation_rows':metrics[1]}
    finally:db.close()


def _taxonomy(path):
    rows=json.loads(Path(path).read_text())
    if not isinstance(rows,list) or not rows:raise ValueError('Pinned taxonomy JSON list required')
    species={}
    for row in rows:
        name,code=row.get('sciName'),row.get('speciesCode')
        if not name or not CODE.fullmatch(str(code or '')):
            raise ValueError('Taxonomy requires scientific names and safe species codes')
        if name in species:raise ValueError('Duplicate scientific name in pinned taxonomy')
        species[name]={'species_code':code,'common_name':row.get('comName')}
    return species


def decisions(taxa,taxonomy,taxonomy_version):
    """Fail-closed decision per (scientific name, source category); one row per pair.

    Exact scientific-name agreement with the pinned authority is required. A domestic/feral
    category is kept only when the source reports that name no other way (for example Rock
    Pigeon); when a species-level category exists as well, the domestic form is a separately
    reportable concept and is excluded instead of inflating the wild species row.
    """
    names={}
    for row in taxa:
        name=row['scientific_name'];category=(row['category'] or '').strip().lower()
        if not name:raise ValueError('EBD row without a scientific name')
        names.setdefault(name,{'common_name':row['common_name'] or '','categories':set()})
        names[name]['categories'].add(category)
    result=[]
    for name,info in sorted(names.items()):
        categories=info['categories'];match=taxonomy.get(name)
        for category in sorted(categories):
            label=category or 'unknown'
            if category in AMBIGUOUS:
                decision,code='unresolved',None
                rationale='spuh/slash/hybrid concept is not an identified species; no inferred detection'
            elif match and category in EXCLUDED and SOURCE_SPECIES_CATEGORIES & categories:
                decision,code='excluded',None
                rationale=('domestic/feral form reported separately from the species-level rows of '
                           'the same name; kept out of the wild species frequency')
            elif match:
                decision,code='accepted',match['species_code']
                rationale=f'scientific-name agreement with pinned eBird taxonomy {taxonomy_version}'
                if category not in SOURCE_SPECIES_CATEGORIES:
                    rationale+=f'; {label} records share the published species row for this name'
            elif category in INFRASPECIFIC:
                binomial=' '.join(name.split()[:2])
                parent=taxonomy.get(binomial) if len(name.split())>=2 else None
                if parent:
                    decision,code='accepted',parent['species_code']
                    rationale=('infraspecific record rolled to a defensible species parent '
                               f'({binomial}) per the recorded crosswalk rule')
                else:
                    decision,code='unresolved',None
                    rationale='infraspecific concept without an exactly matching species parent'
            elif category in EXCLUDED:
                decision,code='excluded',None
                rationale='domestic concept without an exactly matching wild species name'
            else:
                decision,code='unresolved',None
                rationale=f'source category {label} lacks a reviewed species mapping'
            result.append({'scientific_name':name,'common_name':info['common_name'],
                           'source_category':label,'species_code':code or '',
                           'decision':decision,'rationale':rationale})
    return sorted(result,key=lambda r:(r['scientific_name'],r['source_category']))


def build(ebd,taxonomy_path,output,manifest_path,*,taxonomy_version,limits=Limits()):
    ebd,output,manifest_path=Path(ebd).resolve(),Path(output).resolve(),Path(manifest_path).resolve()
    if not ebd.is_relative_to(PRIVATE.resolve()) or not output.is_relative_to(PRIVATE.resolve()):
        raise ValueError('Source and crosswalk must stay in private storage')
    if output.exists():raise ValueError('Immutable crosswalk already exists')
    if not taxonomy_version:raise ValueError('Pinned taxonomy version required')
    taxonomy=_taxonomy(taxonomy_path)
    taxa,metrics=source_taxa(ebd,limits)
    rows=decisions(taxa,taxonomy,taxonomy_version)
    if not any(r['decision']=='accepted' for r in rows):
        raise ValueError('Crosswalk has no accepted species concept')
    private_path(output.parent)
    temporary=output.with_suffix('.part')
    with temporary.open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=FIELDS);writer.writeheader();writer.writerows(rows)
    temporary.replace(output);output.chmod(0o640)
    counts={};categories={}
    for row in rows:counts[row['decision']]=counts.get(row['decision'],0)+1
    for row in taxa:categories[row['category'] or 'unknown']=categories.get(row['category'] or 'unknown',0)+1
    report={'schema':CROSSWALK,'taxonomy_version':taxonomy_version,
            'taxonomy':{'filename':Path(taxonomy_path).name,'bytes':Path(taxonomy_path).stat().st_size,
                        'sha256':digest(taxonomy_path),'species_concepts':len(taxonomy)},
            'ebd':{'filename':ebd.name,'bytes':ebd.stat().st_size,'sha256':digest(ebd)},
            'crosswalk':{'filename':output.name,'bytes':output.stat().st_size,'sha256':digest(output)},
            'source_metrics':metrics,'taxon_categories':categories,'decision_counts':counts,
            'accepted_species_codes':len({r['species_code'] for r in rows if r['decision']=='accepted'}),
            'rules':{'accepted':'exact scientific-name agreement with the pinned taxonomy, or an infraspecific record rolled to an exactly matching species parent',
                     'unresolved':'spuh/slash/hybrid concepts and names absent from the pinned taxonomy; no inferred detection',
                     'excluded':'domestic concepts'},
            'held_names':sorted(r['scientific_name'] for r in rows if r['decision']!='accepted'),
            'evidence':'observed experiment'}
    save(manifest_path,report)
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ebd',type=Path,required=True);parser.add_argument('--taxonomy',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True);parser.add_argument('--manifest',type=Path)
    parser.add_argument('--taxonomy-version',required=True)
    parser.add_argument('--max-input-bytes',type=int,default=7_000_000_000)
    parser.add_argument('--disk-reserve-bytes',type=int,default=20_000_000_000)
    parser.add_argument('--memory-mb',type=int,default=4096);parser.add_argument('--max-spill-bytes',type=int,default=8_000_000_000)
    args=parser.parse_args()
    report=build(args.ebd,args.taxonomy,args.output,args.manifest or args.output.with_suffix('.json'),
                 taxonomy_version=args.taxonomy_version,
                 limits=Limits(max_input_bytes=args.max_input_bytes,disk_reserve_bytes=args.disk_reserve_bytes,
                               memory_mb=args.memory_mb,max_spill_bytes=args.max_spill_bytes))
    print(json.dumps({k:report[k] for k in ['taxon_categories','decision_counts','accepted_species_codes','source_metrics']},indent=2))
