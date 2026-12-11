"""Build the lazy adult research payload from completed analysis and solver materials.
Usage: python tools/make_research.py --inputs _inputs --out site/content/research.json
"""
import argparse
import csv
import hashlib
import json
from decimal import Decimal
from pathlib import Path
from model import validate, sow, terminal, N6
from reach_choice import read_reach_choice
from reach_rules import read_reach_rules

ROOT = Path(__file__).resolve().parents[1]
LIMIT = 300_000
RULES = ('rightmost', 'leftmost', 'extra_right', 'fewest_own', 'most_goals',
         'avoid_reply_extra', 'finish_extra_own', 'finish_safe_extra_own')
SOURCES = ('reach_uniform', 'walk_random', 'walk_mixed', 'endgame_all')
CHOICE_RULES = ('rightmost', 'extra_right', 'finish_safe_extra_own')


def read_tsv(path):
    with path.open('r', encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t'))


def number(s):
    if s == 'NA':
        return None
    return float(s) if '.' in s or 'e' in s.lower() else int(s)


def compact(rows, cols, strings=()):
    return [[r[c] if c in strings else number(r[c]) for c in cols.split()] for r in rows]


def holes(s):
    return [] if s == '-' else [int(x) for x in s.split(',')]


def board(r):
    return validate(tuple(map(int, (r['A_row'] + ',' + r['B_row']).split(','))))


def follow(initial, path):
    p, seat = initial, 1
    for digit in path:
        if terminal(p) is not None:
            raise ValueError('move after terminal')
        p, same, _, _ = sow(p, int(digit)-1)
        if not same:
            seat = 3-seat
    return p, seat


def check(condition, message):
    if not condition:
        raise ValueError(message)



def build_endgame_choice(rows, groups, sample_map, base_map):
    """Restrict the endgame census to positions with both winning and losing moves.

    All other winning positions have only winning moves, so subtract their
    certain hits from each heuristic and from the sum of random probabilities.
    The random input is rounded by the analysis; use Decimal until conversion
    to the JSON number. No choice positions means no conditional rate.
    """
    by_n = {int(r['n']): r for r in rows}
    expected = {n for source, n in groups if source == 'endgame_all' and n >= 2}
    check(len(by_n) == len(rows) and by_n.keys() == expected and
          all(2 <= n <= 8 for n in expected), 'endgame_choice layers mismatch')
    output = []
    for n, r in sorted(by_n.items()):
        key = ('endgame_all', n)
        label = f'endgame_choice {n} stones: '
        sample, base = sample_map[key], base_map[key]
        heur = {h['rule']: h for h in groups[key]}
        positions, W, C = (int(r[k]) for k in ('positions', 'winning_n', 'choice_n'))
        check(sample['mode'] == base['mode'] == 'census' and
              positions == int(sample['sample_n']) == int(sample['population_nonterminal']) and
              W == int(sample['winning_n']) == int(base['winning_n']) and
              0 <= C <= W <= positions, label + 'denominator mismatch')
        certain = W - C
        correct = []
        for rule in CHOICE_RULES:
            overall = int(r[rule + '_correct_n'])
            conditional = int(r[rule + '_choice_correct_n'])
            check(overall == int(heur[rule]['correct_n']) and 0 <= conditional <= C and
                  overall == certain + conditional, label + rule + ' hits mismatch')
            correct.append(conditional)
        random_expected = None
        if W:
            probability = Decimal(base['expected_accuracy_given_win'])
            check(probability.is_finite() and 0 <= probability <= 1,
                  label + 'random baseline invalid')
            if C:
                conditional = (probability * W - certain) / C
                check(0 < conditional < 1, label + 'random choice expectation invalid')
                random_expected = float(conditional)
            else:
                check(probability == 1, label + 'random baseline must be 1 without choice')
        else:
            check(base['expected_accuracy_given_win'] == 'NA', label + 'random baseline without wins')
        output.append(dict(n=n, positions=positions, winning_n=W, choice_n=C,
                           correct_n=correct, rates=[h / C if C else None for h in correct],
                           random_expected=random_expected))
    return dict(source='endgame_all', rules=CHOICE_RULES, rows=output)


def build(inputs, verification):
    a, s = inputs/'analysis_full48', inputs/'solver_full48'
    read = lambda name: read_tsv(a/(name+'.tsv'))
    check((a/'COMPLETE').read_text(encoding='utf-8').strip() == 'analysis_r1 complete', 'analysis not complete')
    run = {r['key']: r['value'] for r in read('run')}
    manifest_path = s/'full48_manifest.tsv'
    digest = hashlib.sha256(manifest_path.read_bytes()).hexdigest()
    check(digest == run['table_manifest_sha256'], 'analysis/solver manifest mismatch')
    maximum, initial, depth = (int(run[k]) for k in ('max_stones', 'initial', 'depth'))
    start = validate((initial,)*12)
    manifest = read_tsv(manifest_path)
    blocks = {(int(r['A']), int(r['B'])): (int(r['positions']), int(r['wins'])) for r in manifest}
    expected = {(A,B) for A in range(maximum+1) for B in range(maximum-A+1)}
    check(len(blocks)==len(manifest) and blocks.keys()==expected, 'manifest blocks incomplete')
    check(all(c==N6[A]*N6[B] and 0<=w<=c for (A,B),(c,w) in blocks.items()), 'manifest count invalid')
    positions, wins = (sum(x[i] for x in blocks.values()) for i in (0,1))
    progress = json.loads((s/'full48_progress.json').read_text(encoding='utf-8'))
    check(progress['stage']=='complete' and progress['positions_done']==positions==progress['positions_total'] and progress['wins_done']==wins and progress['blocks_done']==len(blocks), 'solver not complete')
    readback = (s/'full48_verify.txt').read_text(encoding='utf-8').strip()
    check(readback==f'verified_blocks={len(blocks)} positions={positions} (committed blocks only)', 'readback does not match manifest')
    root, = read('opening_root')
    tree = {}
    for r in read('opening_tree'):
        path = '' if r['path']=='root' else r['path']
        p, seat = follow(start,path)
        legal = [] if terminal(p) is not None else [i+1 for i,x in enumerate(p[:6]) if x]
        winning = holes(r['winning_moves'])
        check(path not in tree and p==board(r) and seat==int(r['seat']) and len(path)==int(r['depth'])<=depth and sum(p)==int(r['n']) and legal==holes(r['legal_moves']) and len(winning)==int(r['winning_count']) and set(winning)<=set(legal), 'opening tree mismatch '+path)
        value = int(r['seat_win'])
        check(value==(int(bool(winning)) if legal else terminal(p)), 'opening value mismatch '+path)
        tree[path] = [seat,value,''.join(map(str,winning))]
    check(tree[''][1]==int(root['first_player_win']) and tree[''][2]==''.join(map(str,holes(root['winning_moves']))), 'root mismatch')
    for path,(seat,value,winning) in tree.items():
        p,_=follow(start,path)
        if len(path)<depth and terminal(p) is None:
            for i,x in enumerate(p[:6],1):
                if x:
                    child=tree[path+str(i)]
                    check((child[1] if child[0]==seat else 1-child[1])==int(str(i) in winning), 'child value mismatch '+path)
    first=[]
    report=(s/'full48_root_report.txt').read_text(encoding='utf-8').splitlines()
    check(report[0]=='root='+('WIN' if tree[''][1] else 'LOSS'), 'solver root differs')
    for r in read('first_turn'):
        path=r['path']; p,seat=follow(start,path); val=int(r['first_player_win_if_optimal_after']); done=r['status']=='completed'
        check(p==board(r) and seat==int(r['seat_after']) and done==(seat==2 or terminal(p) is not None), 'first turn mismatch')
        check(path in tree and tree[path]==[seat,val if seat==1 else 1-val,''.join(map(str,holes(r['winning_next_moves_for_seat_after'])))], 'first turn/tree mismatch')
        expected_line=(f'path={path} value_first={"WIN" if val else "LOSS"} same_after=0' if done else f'prefix={path} value_first={"WIN" if val else "LOSS"} (not a completed first turn)')
        check(expected_line in report, 'solver first turn differs '+path)
        first.append([path,int(done),val])
    expected_first=set()
    def first_paths(path):
        p,seat=follow(start,path)
        for i,x in enumerate(p[:6],1):
            if not x: continue
            child=path+str(i); q,next_seat=follow(start,child)
            expected_first.add(child)
            if next_seat==1 and terminal(q) is None: first_paths(child)
    first_paths('')
    check(len(first)==len(expected_first) and {x[0] for x in first}==expected_first and sum(x[1] for x in first)==int(root['first_turn_complete_paths']), 'first turn coverage')
    strategy={}
    for r in read('opening_strategy'):
        path='' if r['path']=='root' else r['path']; p,seat=follow(start,path)
        check(tree[path]==[seat,int(r['seat_win']),''.join(map(str,holes(r['winning_moves']))) ] and p==board(r), 'strategy/tree mismatch')
        h=0 if r['strategy_move']=='-' else int(r['strategy_move'])
        check(not h or str(h) in tree[path][2], 'strategy is not winning')
        strategy[path]=h
    for path,h in strategy.items():
        p,_=follow(start,path)
        if len(path)<depth and terminal(p) is None:
            allowed=[h] if h else [i+1 for i,x in enumerate(p[:6]) if x]
            check(all(path+str(i) in strategy for i in allowed), 'strategy missing reply')
    pop=read('population'); layers=read('population_layers')
    check(len(pop)==len(blocks) and {(int(r['A']),int(r['B'])) for r in pop}==expected, 'population blocks missing')
    for r in pop:
        A,B=int(r['A']),int(r['B']); check(blocks[A,B]==(int(r['positions']),int(r['wins'])) and int(r['n'])==A+B and int(r['A_minus_B'])==A-B, 'population/manifest mismatch')
    for r in layers:
        n=int(r['n']); selected=[(k,v) for k,v in blocks.items() if sum(k)==n]; non=[v for k,v in selected if all(k)]
        check([int(r[k]) for k in ('all_positions','all_wins','nonterminal_positions','nonterminal_wins')]==[sum(v[0] for _,v in selected),sum(v[1] for _,v in selected),sum(v[0] for v in non),sum(v[1] for v in non)], 'population layer mismatch')
    heur=read('heuristics'); baseline=read('random_baseline'); samples=read('sample_stats')
    groups={}
    for r in heur:
        groups.setdefault((r['source'],int(r['n'])),[]).append(r)
    sample_map={(r['source'],int(r['n'])):r for r in samples}
    base_map={(r['source'],int(r['n'])):r for r in baseline}
    check(groups.keys()==sample_map.keys()==base_map.keys(), 'heuristic groups mismatch')
    accuracy={source:[] for source in SOURCES}
    for (source,n),rs in groups.items():
        by={r['rule']:r for r in rs}; b=base_map[source,n]; sample=sample_map[source,n]
        check(len(rs)==8 and set(by)==set(RULES) and all(r['winning_n']==b['winning_n']==sample['winning_n'] and r['mode']==b['mode']==sample['mode'] for r in rs), 'heuristic denominator mismatch')
        accuracy[source].append([n,sample['mode'],int(sample['sample_n']),int(b['winning_n']),*[compact([by[k]],'correct_n accuracy_given_win lo95 hi95')[0] for k in RULES],compact([b],'expected_accuracy_given_win lo95 hi95')[0]])
    # Selected errors: distinct boards, up to two per (source, low/mid/high band).
    # Selection is illustrative, not a sample frequency. Include each example's exact matching trap stratum.
    mistakes=read('mistakes'); traps=read('trap_stats')
    trap_map={(r['source'],int(r['n']),r['feature'],r['feature_value']):r for r in traps}
    examples=[]; seen=set(); counts={}
    for r in mistakes:
        if r['rule']!='finish_safe_extra_own': continue
        n=int(r['n']); key=(r['source'],0 if n<=8 else 1 if n<=30 else 2); p=board(r)
        if counts.get(key,0)>=2 or p in seen: continue
        t=trap_map[r['source'],n,'winning_moves',str(len(holes(r['winning_moves'])))]
        legal=holes(r['legal_moves']); winning=holes(r['winning_moves']); bad=int(r['chosen_losing_move'])
        check(bad in legal and bad not in winning and bool(winning) and sum(p)==n, 'invalid mistake')
        examples.append([r['source'],n,list(p),bad,winning,compact([t],'feature_value winning_n combo_errors error_rate lo95 hi95')[0]])
        seen.add(p); counts[key]=counts.get(key,0)+1
    v=json.loads(verification.read_text(encoding='utf-8'))
    check(v['status'] in ('pending','complete'), 'invalid independent verification status')
    if v['status']=='complete':
        check(v.get('manifest_sha256')==digest and v.get('evidence') and v.get('positions')==positions, 'independent verification evidence/manifest/count required')
    data = dict(version=1,rules='mancala-basic-48',manifest=digest,initial=initial,maximum=maximum,depth=depth,
        positions=positions,wins=wins,blocks=len(blocks),verification=v,run=run,
        first=first,tree=tree,strategy=strategy,heuristic_rules=RULES,accuracy=accuracy,
        endgame=compact(read('endgame_rules'),'n positions wins immediate_win_positions finish_this_turn_positions all_moves_pass_to_opponent_finish_positions undecided_by_two_certificates'),
        patterns=compact(read('endgame_patterns'),'A A_row B n positions wins win_rate always_winning_moves classification',('A_row','always_winning_moves','classification')),
        examples=examples,population=compact(pop,'n A B A_minus_B positions wins win_rate terminal'),
        layers=compact(layers,'n nonterminal_positions nonterminal_wins win_rate all_positions all_wins'),
        seats=compact(read('seat_stats'),'source games first_wins second_wins first_win_rate lo95 hi95',('source',)),
        endgame_choice=build_endgame_choice(read('endgame_choice'), groups, sample_map, base_map))
    # The production census is required for the 48-stone site. Legacy small
    # synthetic fixtures (different starting stone counts) are not this census.
    if initial == 4 and maximum == 48:
        data['reach_choice'] = read_reach_choice(inputs/'reach_choice_r2/layers.tsv')
        data['reach_rules'] = read_reach_rules(inputs/'reach_rules_r3', inputs/'reach_choice_r2/layers.tsv', data['reach_choice'])
        del data['population'], data['layers']
    return data


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--inputs',type=Path,default=ROOT/'_inputs')
    p.add_argument('--verification',type=Path,default=ROOT/'tools/research_verification.json')
    p.add_argument('--out',type=Path,default=ROOT/'site/content/research.json')
    args=p.parse_args()
    data=build(args.inputs,args.verification)
    raw=(json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False)+'\n').encode('utf-8')
    check(len(raw)<=LIMIT,f'research payload too large: {len(raw)}')
    args.out.write_bytes(raw)
    print(f'{len(raw)} bytes; {len(data["tree"])} opening nodes; {len(data["strategy"])} strategy nodes; {len(data["examples"])} examples; {data["positions"]} positions')


if __name__=='__main__':
    main()
