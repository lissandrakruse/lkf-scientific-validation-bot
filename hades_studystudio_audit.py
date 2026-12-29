#!/usr/bin/env python3
"""Independent regression check of public StudyStudio demo archives, NOT clinical validation."""
import argparse, base64, hashlib, io, json, subprocess, sys, zipfile
from pathlib import Path
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature

UPSTREAM='https://github.com/OHDSI/StudyStudio'
PIN='78f38c02ef632c18f26cc1d9e1631da942a22746'
def sha(data): return hashlib.sha256(data).hexdigest()
def section(data, marker):
    # StudyStudio's documented protected-section convention.
    lines=data.decode('utf-8-sig').replace('\r\n','\n').replace('\r','\n').split('\n')
    idx=next((i for i,line in enumerate(lines) if marker in line),None)
    if idx is None: return None
    normalized=('\n'.join(line.rstrip(' \t') for line in lines[idx+1:]).strip()+'\n').encode()
    return sha(normalized)
def b64u(data): return base64.urlsafe_b64encode(data).rstrip(b'=').decode('ascii')
def unb64(text): return base64.urlsafe_b64decode(text+'='*(-len(text)%4))
def signatures(doc,payload):
    out=[]
    for item in doc['signatures']:
        h=json.loads(unb64(item['protected'])); j=h['jwk']
        jwk={k:j[k] for k in ('crv','kty','x','y')}
        thumb=b64u(hashlib.sha256(json.dumps(jwk,sort_keys=True,separators=(',',':')).encode()).digest())
        valid=False
        try:
            if (h['alg'],j['crv'],j['kty'])!=('ES256','P-256','EC'): raise ValueError('unexpected algorithm')
            public=ec.EllipticCurvePublicNumbers(int.from_bytes(unb64(j['x']),'big'),int.from_bytes(unb64(j['y']),'big'),ec.SECP256R1()).public_key()
            raw=unb64(item['signature'])
            if len(raw)!=64: raise ValueError('invalid signature length')
            der=encode_dss_signature(int.from_bytes(raw[:32],'big'),int.from_bytes(raw[32:],'big'))
            public.verify(der,(item['protected']+'.'+b64u(payload)).encode(),ec.ECDSA(hashes.SHA256()))
            valid=h['kid']==thumb
        except (InvalidSignature, ValueError): pass
        out.append({'valid':valid,'kid':h['kid'],'meaning':h.get('sp:meaning'),'role':h.get('sp:signer',{}).get('role')})
    return out
def audit(blob,cfg,roster=None):
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        names=[i.filename for i in z.infolist() if not i.is_dir()]
        man=[n for n in names if n=='manifest.json' or n.endswith('/manifest.json')]
        if len(man)!=1: raise ValueError('expected exactly one manifest')
        prefix=man[0][:-len('manifest.json')]; payload=z.read(man[0]); manifest=json.loads(payload)
        def read(path): return z.read(prefix+path)
        rows=manifest['files']; bad=[]
        for f in rows:
            try: b=read(f['path'])
            except KeyError: bad.append({'path':f['path'],'reason':'missing'}); continue
            if len(b)!=f['sizeBytes'] or sha(b)!=f['sha256']: bad.append({'path':f['path'],'reason':'size_or_digest'})
        pins=[]
        for p,ex in cfg['expectedHashes'].items():
            try: actual=sha(read(p))
            except KeyError: actual=None
            if actual!=ex: pins.append({'path':p,'type':'whole-file'})
        for p,ex in cfg['protectedSections'].items():
            try: actual=section(read(p),ex['marker'])
            except KeyError: actual=None
            if actual!=ex['sha256']: pins.append({'path':p,'type':'protected-section'})
        sigs=[]; roster_issues=[]
        if roster is not None:
            roster_by_kid={s['kid']:s for s in roster['signers']}
            sigs=signatures(json.loads(read('manifest.jws.json')),payload)
            if not sigs: roster_issues.append('missing-signature')
            for s in sigs:
                r=roster_by_kid.get(s['kid'])
                if not s['valid']: roster_issues.append('invalid signature')
                elif r is None: roster_issues.append('not-enrolled')
                elif r.get('revokedAt'): roster_issues.append('revoked')
                elif r.get('siteId')!=manifest['siteId']: roster_issues.append('site-mismatch')
                elif r.get('role')!=s['role']: roster_issues.append('role-mismatch')
        identity_ok=manifest['studyId']==cfg['studyId'] and manifest['cdmVersion']==cfg['cdmVersion']
        observed='exclude' if bad or pins or roster_issues or not identity_ok else 'adopt'
        return {'site':manifest['siteId'],'archive_sha256':sha(blob),'entries':len(rows),'manifest_issues':bad,'pin_issues':pins,'signatures':len(sigs),'valid_signatures':sum(s['valid'] for s in sigs),'roster_issues':roster_issues,'identity_ok':identity_ok,'integrity_decision':observed}
def main():
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('checkout',type=Path); args=ap.parse_args(); root=args.checkout.resolve()
    commit=subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'],text=True).strip()
    if commit!=PIN: ap.error(f'Expected upstream commit {PIN}, got {commit}')
    dirty=subprocess.check_output(['git','-C',str(root),'status','--porcelain','--','samples'],text=True)
    if dirty.strip(): ap.error('Synthetic sample directory contains local changes; use a clean checkout.')
    p=root/'samples'; results=[]; coord=[]
    for kind in ('standard','r-script','regulatory'):
        directory=p/kind; config_path=directory/'protocol'/'study_config.json'; cfgraw=config_path.read_bytes(); cfg=json.loads(cfgraw); roster=None
        if kind=='regulatory':
            rpath=directory/'roster'/'signer_roster.json'; rraw=rpath.read_bytes(); roster=json.loads(rraw)
            for label,doc,payload,meaning in [('protocol',config_path.with_suffix('.jws.json'),cfgraw,'protocol-issued'),('roster',rpath.with_suffix('.jws.json'),rraw,'roster-approved')]:
                checked=signatures(json.loads(doc.read_bytes()),payload); approved={x['kid'] for x in roster['signers'] if x['role']=='coordinator' and not x.get('revokedAt')}
                coord.append({'artifact':label,'valid_signatures':sum(x['valid'] for x in checked),'matches_demo_roster':bool(checked) and all(x['valid'] and x['kid'] in approved and x['meaning']==meaning for x in checked),'key_ids':[x['kid'] for x in checked]})
        for letter in 'ABCD':
            study='FACT_REL_2026' if kind=='r-script' else 'ACEI_ANGIO_2026'
            path=directory/'packs'/f'Site_{letter}_{study}.studypack.zip'
            row=audit(path.read_bytes(),cfg,roster); expected='adopt' if letter in 'AB' else 'exclude'
            row.update({'scenario':kind,'fixture':str(path.relative_to(root)),'expected':expected,'matches_expected':row['integrity_decision']==expected and row['site']==f'Site_{letter}'})
            results.append(row)
    expected_reasons={('standard','Site_C'):'manifest_issues',('standard','Site_D'):'pin_issues',('r-script','Site_C'):'pin_issues',('r-script','Site_D'):'manifest_issues',('regulatory','Site_C'):'roster_issues',('regulatory','Site_D'):'roster_issues'}
    for row in results:
        reason=expected_reasons.get((row['scenario'],row['site']))
        row['matches_expected_reason']=bool(row[reason]) if reason else not any(row[k] for k in ('manifest_issues','pin_issues','roster_issues'))
    all_ok=all(x['matches_expected'] and x['matches_expected_reason'] for x in results) and all(x['matches_demo_roster'] for x in coord) and len({tuple(x['key_ids']) for x in coord})==1
    report={'upstream':UPSTREAM,'revision':commit,'synthetic_only':True,'test_scope':'independent listed file size/SHA-256, protocol pin, public detached signature and simplified demo-roster checks; not the full UI/application or actual clinical/regulatory certification','all_expected':all_ok,'decisions_matched':sum(r['matches_expected'] for r in results),'manifest_entries_checked':sum(r['entries'] for r in results),'manifest_mismatches':sum(len(r['manifest_issues']) for r in results),'pack_signatures_valid':sum(r['valid_signatures'] for r in results),'coordinator_checks':coord,'cases':results}
    print(json.dumps(report,indent=2)); return 0 if all_ok else 1
if __name__=='__main__': sys.exit(main())
