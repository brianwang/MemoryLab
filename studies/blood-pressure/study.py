"""NHANES 2011–2014: a cross-sectional exercise, not a medical device."""
from pathlib import Path
import hashlib, shutil, subprocess, time
from http.client import HTTPException
from urllib.request import urlopen
import pandas as pd
import numpy as np
from scipy.stats import t

ROOT = Path(__file__).resolve().parent
BASE = 'https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/{}/DataFiles/{}'
CYCLES = [(2011, 'G'), (2013, 'H')]
OUTCOMES = {'CFDCSR':'延迟回忆', 'CFDDS':'数字符号替换'}
BP = [f'BPXSY{i}' for i in range(1, 5)]

def download(url):
    # Use curl if available. Retry incomplete transfers before caching anything.
    if shutil.which("curl"):
        try:
            return subprocess.check_output(["curl","-q","-fsSL","--retry","2",
                                            "--max-time","90",url])
        except subprocess.CalledProcessError:
            pass
    for attempt in range(3):
        try:
            with urlopen(url, timeout=90) as stream:
                return stream.read()
        except (OSError, HTTPException):
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)

def load(year, suffix, kind, columns):
    name = f'{kind}_{suffix}.xpt'
    dest = ROOT/'data'/name
    dest.parent.mkdir(exist_ok=True)
    hashes = dict(reversed(line.split()) for line in (ROOT/'SHA256SUMS').read_text().splitlines())
    if dest.exists():
        data = dest.read_bytes()
    else:
        print('CDC download', name)
        data = download(BASE.format(year, name))
    if hashlib.sha256(data).hexdigest() != hashes['data/'+name]:
        raise ValueError(f'{name}: 数据与原版本不同，请核对 CDC 发布页和校验值。')
    if not dest.exists():
        dest.write_bytes(data)
    frame = pd.read_sas(dest, format='xport')[['SEQN']+columns]
    # Some readers decode SAS XPORT numeric zero as a tiny positive float.
    return frame.mask(frame.abs() < 1e-50, 0.)

def survey():
    pieces = []
    for year, suffix in CYCLES:
        d = load(year, suffix, 'DEMO', ['RIDAGEYR','RIAGENDR','DMDEDUC2',
                                       'WTMEC2YR','SDMVSTRA','SDMVPSU'])
        for kind, cols in [('BPX', BP), ('CFQ', list(OUTCOMES))]:
            d = d.merge(load(year,suffix,kind,cols), how='left', on='SEQN', validate='1:1')
        pieces.append(d.assign(year=year))
    d = pd.concat(pieces, ignore_index=True)
    assert d.SEQN.is_unique
    d = d.loc[d.WTMEC2YR > 0].copy()
    d['w'] = d.WTMEC2YR / len(CYCLES)
    d['n_readings'] = d[BP].count(axis=1)
    d['sbp'] = d[BP].mean(axis=1)
    return d

def design_variance(scores, strata, psu):
    """One linearized contribution per examinee, zeros outside the domain."""
    tab = pd.DataFrame({'z': scores, 'h': strata, 'j': psu})
    totals = tab.groupby(['h','j']).z.sum()
    groups = totals.groupby(level=0)
    n = groups.size()
    if n.min() < 2:
        raise ValueError('Single-PSU stratum')
    variance = (groups.var(ddof=1) * n).sum()
    return float(variance), int((n-1).sum())

def fit(d, outcome, mask, adjusted):
    a = d[mask]
    cols = [np.ones(len(a)), (a.sbp - 130)/10]
    if adjusted:
        cols += [a.RIDAGEYR-70, a.RIAGENDR==2, a.year==2013]
        cols += [a.DMDEDUC2==k for k in (2,3,4,5)]
    x = np.column_stack(cols).astype(float)
    w, y = a.w.to_numpy(), a[outcome].to_numpy()
    xtw = x.T * w
    mapping = np.linalg.solve(xtw @ x, xtw)
    beta = mapping @ y
    residual = y - x @ beta
    assert np.allclose((xtw @ residual)/w.sum(), 0., atol=1e-7)
    scores = np.zeros(len(d))
    scores[mask] = mapping[1] * residual
    v, df = design_variance(scores, d.SDMVSTRA, d.SDMVPSU)
    se = np.sqrt(v)
    margin = t.ppf(.975, df) * se
    return dict(n=len(a), beta=beta[1], se=se, low=beta[1]-margin, high=beta[1]+margin, df=df)

def analyze(d):
    eligible = d.RIDAGEYR.ge(60)
    valid = eligible & d.sbp.notna() & d.DMDEDUC2.isin(range(1,6)) & d.RIAGENDR.isin([1,2])
    rows=[]
    for outcome in OUTCOMES:
        for min_reads in [1,2]:
            mask = valid & d[outcome].notna() & d.n_readings.ge(min_reads)
            for adj in (False,True):
                rows.append(dict(outcome=outcome, min_reads=min_reads, adjusted=adj,
                                 **fit(d,outcome,mask,adj)))
    return pd.DataFrame(rows)

if __name__=='__main__':
    d = survey()
    result = analyze(d)
    print('60岁及以上且体检权重大于零', int(d.RIDAGEYR.ge(60).sum()))
    print(result.to_string(index=False))
    result.to_csv(ROOT/'results.csv',index=False,float_format='%.6f')
    print('横断面关联，不能推断降压效果或个人发病风险。')
