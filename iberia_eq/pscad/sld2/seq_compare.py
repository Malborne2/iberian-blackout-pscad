r"""Compare the control-signal data flow of two PSCAD builds step by step (S36-sld sec 7).

Each build's generated Fortran is flattened into the order EMTDC runs it in one time step: MainDyn (module and component Dyn
subroutines inlined at their CALL), the network solution, then MainOut (Out subroutines inlined). Two time steps are then
simulated symbolically: every variable carries the origin of its value (the block statement that computed it) and the step it
was computed in. For every block statement of the second step the checker records, for each signal it reads, that origin and
its age (0 = this step, 1 = the step before). Two builds compute the same numbers step by step only if every block reads the
same origins with the same ages.

Modelled PSCAD rules:
  - a module's Dyn routine gets its inputs as arguments at its CALL; its Out routine has no arguments: it reads the inputs
    copied at that Dyn CALL (Dsdyn <-> Dsout transfer), and its outputs computed in Out reach the parent at the next Dyn CALL;
  - radio links are global: a receiver reads the value the transmitter last wrote;
  - copies that compute nothing are transparent: radio links, the DSOUT pass-through (smpout, <name>_s = <name>), module ports.
The initialisation routines (_Begin) are compared separately with --begin (statement order only).

usage: python seq_compare.py <build dir A> <build dir B> [--show N] [--group]       build dir = folder with Main.f
Exit code 0 = identical data flow.
"""
import re, sys, os, collections

ID = re.compile(r'[A-Za-z_@][A-Za-z0-9_@]*')
KW = set("""IF THEN ELSE ELSEIF ENDIF END DO ENDDO CALL REAL INTEGER LOGICAL GT LT GE LE EQ NE AND OR NOT TRUE FALSE
MIN MAX ABS SQRT EXP LOG SIN COS ATAN2 ATAN INT NINT FLOAT DBLE MOD SIGN RETURN CONTINUE GOTO TIMEZERO TIME DELT""".split())
NOISE = re.compile(r'^(RVD\d+_\d+|IVD\d+_\d+|LVD\d+_\d+|ICALL_NO|NCALL_NO|ISTOF|ISTOI|ISTOL|ISTOC|IPGB|FILENAME|NNODE|NTXFR|NCSC\w*|'
                   r'NSTOF|NSTOI|NSTOL|NSTOC|NRTCF|NEXC|IT_\d+|TCF|TCI|ICNT)$')
UNITS = {'RES_Plant', 'SyncUnit', 'PumpUnit', 'DS'}      # unit models: black boxes (arguments in / out), instance order differs
RADIO_C = re.compile(r"\[radiolink\] Wireless connection '(\w+)'")


def joined(path):
    """Fortran lines with '&' continuations joined, comments dropped; a radio link's TX(TXRX(..)) becomes RADIO_<name>"""
    out, cur, radio = [], '', None
    for ln in open(path, encoding='latin-1'):
        s = ln.rstrip('\n')
        m = RADIO_C.search(s)
        if m: radio = m.group(1).upper()
        if s[:1] in 'cC!*' or s.strip().startswith('!'):
            continue
        s = s.split('!')[0].rstrip()
        if 'TX(TXRX(' in s and radio:
            s = re.sub(r'TX\(TXRX\([^)]*\)\)', 'RADIO_' + radio, s); radio = None
        if s.lstrip().startswith('&'):
            cur += s.lstrip()[1:]
        else:
            if cur: out.append(cur)
            cur = s
        if cur.endswith('&'): cur = cur[:-1]
    if cur: out.append(cur)
    return out


def load(bdir):
    subs, intents = {}, {}
    for f in os.listdir(bdir):
        if not f.endswith('.f'): continue
        name = None
        for s in joined(os.path.join(bdir, f)):
            m = re.match(r'\s+SUBROUTINE\s+(\w+)\s*\((.*)\)', s) or re.match(r'\s+SUBROUTINE\s+(\w+)\s*()$', s)
            if m:
                name = m.group(1); subs[name] = ([p.strip().upper() for p in m.group(2).split(',') if p.strip()], [])
                intents[name] = {}; continue
            if name is None: continue
            if re.match(r'\s+END\s*$', s) or re.match(r'\s+END SUBROUTINE', s): name = None; continue
            mi = re.match(r'\s+(?:REAL|INTEGER|LOGICAL)\s*,\s*INTENT\((IN|OUT|INOUT)\)\s*::\s*(.*)', s, re.I)
            if mi:
                for v in mi.group(2).split(','): intents[name][v.strip().split('(')[0].upper()] = mi.group(1).upper()
                continue
            subs[name][1].append(s)
    return subs, intents


def signals(bdir):
    sig = set()
    for f in os.listdir(bdir):
        if not f.endswith('.f'): continue
        on = False
        for ln in open(os.path.join(bdir, f), encoding='latin-1'):
            if ln.startswith('!'):
                on = 'Control Signals' in ln or 'Subroutine Arguments' in ln; continue
            if on:
                m = re.match(r'\s+(?:REAL|INTEGER|LOGICAL)\b(?:\s*,\s*INTENT\(\w+\)\s*::)?\s*(.*)', ln, re.I)
                if m: sig |= {v.strip().split('(')[0].upper() for v in m.group(1).split(',') if v.strip()}
    return {v for v in sig if not NOISE.match(v)}


def split_args(s):
    d, cur, res = 0, '', []
    for ch in s:
        d += (ch == '(') - (ch == ')')
        if ch == ',' and d == 0: res.append(cur); cur = ''
        else: cur += ch
    if cur.strip(): res.append(cur)
    return res


def flatten(subs, intents, root, sec, out, ns=''):
    """[(written var, read vars, section, where, kind)]; kind 'blk' (a block's statement) or 'copy' (transparent).
    Variables of a module carry its namespace '<module>::'; radio links (RADIO_<name>) are global."""
    q = lambda v: v if v.startswith('RADIO_') else ns + v
    params, body = subs[root]
    for s in body:
        t = s.strip()
        if re.match(r'(STOF|STOI|STOL|STOC)\s*\(', t) or re.match(r'\w+\s*=\s*STO[FILC]\s*\(', t): continue
        mc = re.match(r'(?:IF\s*\(.*\)\s*)?CALL\s+(\w+)\s*(?:\((.*)\))?\s*$', t)
        if mc:
            callee, args = mc.group(1), mc.group(2) or ''
            if callee.endswith('_Begin') or callee.startswith('EMTDC_'): continue
            if callee not in subs:                       # library routine (meters ..): signal arguments are its outputs
                a = [x.strip().upper() for x in split_args(args)]
                for x in a:
                    if ID.fullmatch(x): out.append((q(x), set(), sec, callee, 'blk'))
                continue
            a = [x.strip().upper() for x in split_args(args)]; prm = subs[callee][0]
            base = callee[:-3]
            module = (base + 'Dyn' in subs and base + 'Out' in subs and subs[base + 'Out'][0] == [] and callee.endswith(('Dyn', 'Out'))
                      and base not in UNITS)
            if module and len(prm) == len(a):
                m_ns = base + '::'
                if callee.endswith('Dyn'):
                    for p, x in zip(prm, a):                 # inputs copied in at the CALL
                        if intents[callee].get(p) in ('IN', 'INOUT') and ID.fullmatch(x): out.append((m_ns + p, {q(x)}, sec, callee, 'copy'))
                    flatten(subs, intents, callee, sec, out, m_ns)
                    for p, x in zip(prm, a):                 # outputs copied out at the return
                        if intents[callee].get(p) in ('OUT', 'INOUT') and ID.fullmatch(x): out.append((q(x), {m_ns + p}, sec, callee, 'copy'))
                else:
                    flatten(subs, intents, callee, sec, out, m_ns)   # no arguments: the module's own variables only
                continue
            ins = [x for p, x in zip(prm, a) if intents[callee].get(p, 'INOUT') in ('IN', 'INOUT')] if prm else a
            outs = [x for p, x in zip(prm, a) if intents[callee].get(p, 'INOUT') in ('OUT', 'INOUT')] if prm else []
            rd = {q(v) for x in ins for v in ID.findall(x.upper())} - {q(k) for k in KW}
            for o in outs:
                if ID.fullmatch(o): out.append((q(o), rd, sec, callee, 'blk'))
            continue
        ma = re.match(r'(?:IF\s*\((.*?)\)\s*)?([A-Za-z_]\w*)\s*(\(.*?\))?\s*=(?!=)\s*(.*)$', t)
        if not ma or re.match(r'(ELSEIF|ELSE|DO)\b', t.upper()): continue
        cond, w, idx, rhs = ma.groups(); w = w.upper()
        if w in ('IF',): continue
        rd = {q(v.upper()) for v in ID.findall((rhs or '') + ' ' + (cond or '') + ' ' + (idx or '')) if v.upper() not in KW}
        src = (rhs or '').strip().upper()
        kind = 'copy' if (w.startswith('RADIO_') or src.startswith('RADIO_') and ID.fullmatch(src)
                          or (w.endswith('_S') and ID.fullmatch(src) is not None)) else 'blk'   # smpout: <name>_s = <one variable>
        out.append((q(w), rd, sec, root, kind))
    return out


def bare(v): return v.split('::')[-1]


def program(bdir, begin=False):
    subs, intents = load(bdir); sig = signals(bdir)
    roots = [('MainDyn_Begin', 'DynB'), ('MainOut_Begin', 'OutB')] if begin else [('MainDyn', 'Dyn'), ('MainOut', 'Out')]
    prog = []
    for r, sec in roots: prog += flatten(subs, intents, r, sec, [])
    keep = lambda v: bare(v) in sig or v.startswith('RADIO_') or bare(v).endswith('_S') and bare(v)[:-2] in sig
    return [(w, {r for r in rd if keep(r)}, sec, where, kind) for w, rd, sec, where, kind in prog if keep(w)]


def dataflow(prog):
    """{(var, k): (section, sorted [(origin, age)], where)} for the block statements of step 2 of a 2-step simulation"""
    val = collections.defaultdict(lambda: ('init', None)); res = {}
    for step in (1, 2):
        seen = collections.Counter()
        for w, rd, sec, where, kind in prog:
            if kind == 'copy':
                val[w] = val[next(iter(rd))] if len(rd) == 1 else ('init', None); continue
            k = seen[bare(w)]; seen[bare(w)] += 1
            if step == 2:
                reads = sorted((str(val[r][0]), -1 if val[r][1] is None else step - val[r][1]) for r in rd if bare(r) != bare(w))
                res[(bare(w), k)] = (sec, reads, where)
            val[w] = ((bare(w), k), step)
    return res


def main():
    a, b = sys.argv[1], sys.argv[2]
    show = int(sys.argv[sys.argv.index('--show') + 1]) if '--show' in sys.argv else 40
    if '--begin' in sys.argv:
        pa = [w for w, *_ in program(a, True)]; pb = [w for w, *_ in program(b, True)]
        print('initialisation writes: A', len(pa), 'B', len(pb), '| same set:', sorted(set(pa)) == sorted(set(pb)))
        return
    ta, tb = dataflow(program(a)), dataflow(program(b))
    keys = sorted(set(ta) & set(tb)); only_a, only_b = sorted(set(ta) - set(tb)), sorted(set(tb) - set(ta))
    dsec = [(k, ta[k][0], tb[k][0], tb[k][2]) for k in keys if ta[k][0] != tb[k][0]]
    dread = [(k, ta[k][1], tb[k][1], tb[k][2]) for k in keys if ta[k][1] != tb[k][1]]
    print(f'block writes A {len(ta)}  B {len(tb)}  common {len(keys)}  only A {len(only_a)}  only B {len(only_b)}')
    print(f'section differs: {len(dsec)}   inputs (origin, age) differ: {len(dread)}')
    for k, sa, sb, wb in dsec[:show]: print(f'  SEC  {k[0]}#{k[1]:<2} {sa}->{sb}  ({wb})')
    for k, ra, rb, wb in dread[:show]:
        x = sorted(set(ra) - set(rb)); y = sorted(set(rb) - set(ra))
        print(f'  READ {k[0]}#{k[1]:<2} A only {x[:3]}  B only {y[:3]}  ({wb})')
    if '--group' in sys.argv:
        print('  section diffs by B location:', dict(collections.Counter(d[3] for d in dsec)))
        print('  input diffs by B location:', dict(collections.Counter(d[3] for d in dread)))
    if only_a or only_b: print('  only A:', [f'{w}#{k}' for w, k in only_a[:10]], ' only B:', [f'{w}#{k}' for w, k in only_b[:10]])
    sys.exit(0 if not dsec and not dread and not only_a and not only_b else 1)


if __name__ == '__main__':
    main()
