"""Independent reference recipe and validation for gaiaCatalog #18.

MapBiomas metadata/translated class legend attribution: Projeto MapBiomas,
annual land-use and land-cover mapping, Collection 11, CC BY 4.0.
The geospatial binaries are NOT verified by this script.
"""
import argparse
import copy
import hashlib
import json
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

SCHEMA_URL = 'https://raw.githubusercontent.com/OHDSI/gaiaCatalog/ef8b2757bfbc64fa052430807a6e87e7f866694a/schema/generated/gaia_recipe_v0_1.schema.json'
SCHEMA_SHA256 = '9928a650e93611d46832ff2d8cef322cb97ce6ab1b9d9167fbb686c0767fdb96'
SOURCE = 'https://brasil.mapbiomas.org/iniciativas-e-produtos/cobertura-e-uso-da-terra/cobertura-30m/cobertura/'
FAQ = 'https://brasil.mapbiomas.org/faq/'
BASE = 'https://storage.googleapis.com/mapbiomas-public/initiatives/brasil/collection11/lulc/coverage/brazil_coverage'
YEARS = (2024, 2025)
LEGEND = {1:'Forest (level 1)',3:'Forest formation',6:'Floodable forest',4:'Savanna formation',7:'Flooded savanna (beta)',5:'Mangrove',49:'Wooded restinga',10:'Herbaceous and shrub vegetation (level 1)',11:'Flooded fields and wetlands',77:'Herbaceous shrubland',12:'Grassland',84:'Salt marsh (beta)',50:'Herbaceous or shrub restinga',32:'Hypersaline tidal flat (apicum)',29:'Rock outcrop',14:'Agriculture and livestock (level 1)',15:'Pasture',18:'Agriculture',19:'Temporary crop',39:'Soybean',20:'Sugarcane',40:'Rice',62:'Cotton (beta)',41:'Other temporary crops',36:'Perennial crop',46:'Coffee',47:'Citrus',35:'Oil palm',48:'Other perennial crops',9:'Tree plantation',21:'Mosaic of uses',22:'Non-vegetated area (level 1)',23:'Beach, dune and sand area',24:'Urbanized area',30:'Mining',75:'Photovoltaic power plant',91:'Wind farm (beta)',25:'Other non-vegetated area',26:'Water body (level 1)',33:'River, lake and ocean',31:'Aquaculture'}

def filename(y):
    return f'brazil_coverage-col11_{y}.tif'

def recipe():
    rid = 'br_2024_2025_mapbiomas_col11_land_cover'
    iid = 'https://w3id.org/ohdsi/gaia/recipe/' + rid
    ctx = {'schema':'http://schema.org/','cdif':'https://w3id.org/cdif/','cdi':'http://ddialliance.org/Specification/DDI-CDI/1.0/RDF/','geocr':'http://mlcommons.org/croissant/geocr/','geosparql':'http://www.opengis.net/ont/geosparql#','dcterms':'http://purl.org/dc/terms/','spdx':'http://spdx.org/rdf/terms#','gaia':'https://w3id.org/ohdsi/gaia/'}
    return {
        '@context':ctx,'@id':iid,'@type':['schema:Dataset'],
        'schema:identifier':{'@type':['schema:PropertyValue'],'schema:propertyID':{'@id':'https://w3id.org/ohdsi/gaia/recipe/'},'schema:value':rid},
        'schema:name':'MapBiomas Brazil Collection 11 LULC (2024–2025 pilot)',
        'schema:description':'DRAFT; two years drawn from the MapBiomas annual national categorical Landsat-derived 30 m nominal time series (1985–2025). Environmental exposure context, not individual exposure or diagnosis. Published WGS84 native data; EPSG:4326 and proposed uint8 must be confirmed on each actual GeoTIFF. Published legend contains hierarchy and beta classes; presence of every code is not asserted. Missing-data code not asserted; inspect TIFF nodata/masks first. Use nearest-neighbour only for categorical resampling. For area use equal-area CRS or geodesic pixel area, not 900 m² per geographic pixel. Report valid fraction; do not treat missing as zero exposure.',
        'schema:version':'Collection 11','schema:dateModified':'2026-12-29',
        'schema:publisher':{'@type':['schema:Organization'],'schema:name':'MapBiomas Brasil'},
        'schema:url':SOURCE,'schema:license':['https://creativecommons.org/licenses/by/4.0/'],
        'schema:conditionsOfAccess':['Open access with attribution to Projeto MapBiomas, annual land-cover/use mapping, collection 11, access date and source URL. Public download URL pattern published by MapBiomas; binary retrieval was not confirmed.'],
        'gaia:representation':'raster',
        'geosparql:crs':{'@id':'http://www.opengis.net/def/crs/EPSG/0/4326'},
        'geocr:spatialResolution':{'schema:value':30,'schema:unitCode':'http://qudt.org/vocab/unit/M'},
        'geocr:temporalResolution':'P1Y',
        'gaia:validity':{'gaia:start':'2024','gaia:end':'2025','gaia:layout':'file_per_period'},
        'gaia:updateFrequency':'annual series; fixed pilot 2024–2025',
        'schema:distribution':[{'@type':['schema:DataDownload'],'schema:contentUrl':BASE+'/'+filename(y),'schema:encodingFormat':'image/tiff'} for y in YEARS],
        'schema:variableMeasured':[{'@id':iid+'/var/land_cover','@type':['schema:PropertyValue','cdi:InstanceVariable'],'schema:name':'land_cover','schema:description':'Nominal class ID, dimensionless and unordered; uint8 is provisional, not measured.','cdif:role':'Measure','cdif:physicalDataType':'uint8','gaia:band':1,'gaia:valueDomain':[{'gaia:code':str(k),'gaia:label':v} for k,v in LEGEND.items()]}],
        'gaia:files':[{'gaia:path':filename(y),'gaia:period':{'gaia:start':str(y),'gaia:end':str(y)}} for y in YEARS],
        'gaia:retrieval':{'gaia:method':'download','gaia:url':BASE},
        'schema:subjectOf':{'dcterms:conformsTo':[{'@id':'https://w3id.org/ohdsi/gaia/recipe/0.1'}]}
    }

def head(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url,method='HEAD'), timeout=12) as r:
            return {'url':url,'http_status':r.status,'content_type':r.headers.get('Content-Type'),'content_length':r.headers.get('Content-Length'),'etag':r.headers.get('ETag'),'last_modified':r.headers.get('Last-Modified'),'binary_verified':False}
    except Exception as exc:
        return {'url':url,'http_status':getattr(exc,'code',None),'error_type':type(exc).__name__,'binary_verified':False}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--schema',type=Path)
    parser.add_argument('--recipe-only',action='store_true')
    parser.add_argument('--probe',action='store_true')
    args = parser.parse_args()
    rec = recipe()
    if args.recipe_only:
        print(json.dumps(rec,ensure_ascii=False,indent=2))
        return 0
    import jsonschema
    if args.schema:
        raw = args.schema.read_bytes()
    else:
        with urllib.request.urlopen(SCHEMA_URL, timeout=15) as response:
            raw = response.read()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != SCHEMA_SHA256:
        raise SystemExit(f'Pinned schema hash mismatch: {digest}')
    val = jsonschema.Draft201909Validator(json.loads(raw))
    val.check_schema(val.schema)
    errors = [{'path':e.json_path,'message':e.message} for e in val.iter_errors(rec)]
    cases = {
        'no CRS': lambda x:x.pop('geosparql:crs'),
        'bad dtype':lambda x:x['schema:variableMeasured'][0].update({'cdif:physicalDataType':'not_a_dtype'}),
        'no license':lambda x:x.pop('schema:license'),
        'no retrieval URL':lambda x:x['gaia:retrieval'].pop('gaia:url'),
        'no files':lambda x:x.pop('gaia:files'),
        'bad period':lambda x:x['gaia:validity'].update({'gaia:end':'2025-12-31-bogus'}),
        'band zero':lambda x:x['schema:variableMeasured'][0].update({'gaia:band':0}),
        'unknown field':lambda x:x.update({'gaia:represenation':'raster'})
    }
    controls = {}
    for name,change in cases.items():
        item = copy.deepcopy(rec)
        change(item)
        controls[name] = not val.is_valid(item)
    report = {'checked_at_utc':datetime.now(timezone.utc).isoformat(),
              'issue':'https://github.com/OHDSI/gaiaCatalog/issues/18',
              'schema':SCHEMA_URL,'schema_sha256':digest,
              'schema_valid':not errors,'errors':errors,'negative_controls_rejected':controls,
              'legend_codes':len(LEGEND),'metadata_sources':[SOURCE,FAQ],
              'data_status':'UNVERIFIED: no raster read, metadata probes (if requested) are HTTP only; CRS/dtype/nodata/actual classes need pixel/header validation and SHA-256 before ingest',
              'http_head':[head(BASE+'/'+filename(y)) for y in YEARS] if args.probe else []}
    print(json.dumps(report,ensure_ascii=False,indent=2))
    return int(bool(errors) or not all(controls.values()))

if __name__ == '__main__':
    raise SystemExit(main())
