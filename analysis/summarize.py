#!/usr/bin/env python3
"""Generate a compact Japanese report from completed TSV output (no external packages)."""
import csv
import sys
from collections import defaultdict
from pathlib import Path

RULES = ('rightmost', 'extra_right', 'finish_safe_extra_own')
POPULATIONS = {
    'reach_uniform': '初期盤から到達できる非終局（手番の人から見た盤）の集合。石数ごとに、抽出上限以下なら異なる局面を1回ずつ全数、上限を超えれば集合から一様に復元抽出する。復元抽出では同じ盤が複数回入る。',
    'walk_random': '初期盤から両者が毎着手、合法手を一様に無作為選択する模擬対局。各石数の非終局が現れた対局から、その石数で現れた非終局を一様に1件ずつ抽出する。同じ盤でも別の対局なら別の標本となる。',
    'walk_mixed': '初期盤から両者が毎着手、80%で安全複合、20%で一様な無作為合法手を選ぶ模擬対局。各石数の非終局が現れた対局から、その石数で現れた非終局を一様に1件ずつ抽出する。同じ盤でも別の対局なら別の標本となる。',
    'endgame_all': '指定された石数以下の全非終局（両陣に1石以上）。初期盤から到達できるかどうかは問わない。各盤を1回ずつ数える。',
}


def read_tsv(path):
    with path.open(encoding='utf-8') as f:
        return list(csv.DictReader(f, delimiter='\t'))


def pct(x):
    return '—' if x == 'NA' else f'{float(x):.1%}'


def line(r, k, lo, hi):
    return f'{pct(r[k])} [{pct(r[lo])}, {pct(r[hi])}]' if r[k] != 'NA' else '—'


def all_win_bounds(winning, legal):
    """Bounds on the number of W=L from separate histograms of 1<=W<=L<=6.

    For L=i, at most the prefix surplus of W<i not already used for L<i
    can be paired with W<i. The remainder must have W=i. Conversely, at
    most min(W=i,L=i) can be equal. Sum these valid bounds; never guess a
    joint distribution from marginal histograms.
    """
    lower = upper = surplus = 0
    for w, l in zip(winning, legal):
        lower += max(0, l - surplus)
        upper += min(w, l)
        surplus += w - l
        if surplus < 0:
            raise ValueError('勝ち手数・合法手数の度数が不整合')
    if surplus:
        raise ValueError('勝ち手数・合法手数の合計が不一致')
    return lower, upper


def choice_from_marginals(r, h, traps):
    """Only certify exact choice-needed counts supported by trap_stats.tsv."""
    key = r['source'], r['n']
    total = int(r['winning_n'])
    hit = int(h('finish_safe_extra_own')['correct_n'])

    def histogram(feature, correct_only):
        counts = []
        for i in range(1, 7):
            count, errors = traps.get((*key, feature, i), (0, 0))
            counts.append(count - errors if correct_only else count)
        if sum(counts) != (hit if correct_only else total):
            raise ValueError(f'trap_stats.tsv の度数が不整合: {key}, {feature}')
        return counts

    # All-winning positions are always correctly answered by every rule.
    # Thus even within the safe-combo-correct subset their count is unchanged.
    bounds = [all_win_bounds(histogram('winning_moves', subset),
                             histogram('legal_moves', subset)) for subset in (False, True)]
    lo = max(b[0] for b in bounds)
    hi = min(b[1] for b in bounds)
    if lo > hi:
        raise ValueError(f'trap_stats.tsv の度数が不整合: {key}')
    if lo != hi:
        return None
    needed = total - lo
    correct = tuple(int(h(rule)['correct_n']) - lo for rule in RULES)
    if not all(0 <= k <= needed for k in correct):
        raise ValueError(f'選び分けの正答数が不整合: {key}')
    return needed, correct


def choice_counts(r, h, traps, endgame):
    counts = choice_from_marginals(r, h, traps)
    if r['source'] == 'endgame_all' and r['n'] in endgame:
        # Independent 2..8-stone census from a small solver table. Do not
        # silently attach it to results with different original totals.
        e = endgame[r['n']]
        if (r['mode'] != 'census' or e['positions'] != r['sample_n'] or
                e['winning_n'] != r['winning_n'] or
                any(e[rule + '_correct_n'] != h(rule)['correct_n'] for rule in RULES)):
            raise ValueError(f'小表の補足集計と元TSVが不一致: {r["n"]}石')
        small = (int(e['choice_n']), tuple(int(e[rule + '_choice_correct_n']) for rule in RULES))
        if counts is not None and counts != small:
            raise ValueError(f'小表と周辺度数の選び分け集計が不一致: {r["n"]}石')
        return small
    return counts


def choice_text(counts):
    if counts is None:
        return '未集計'
    n, correct = counts
    return '・'.join(f'{k}/{n}' for k in correct)


def main():
    p = Path(sys.argv[1]) if len(sys.argv) == 2 else None
    if p is None or not (p/'COMPLETE').is_file():
        raise SystemExit('使い方: python3 summarize.py 完了した結果ディレクトリ（COMPLETE 必須）')
    def read(f):
        return read_tsv(p/f)
    meta={r['key']:r['value'] for r in read('run.tsv')}
    root=read('opening_root.tsv')[0]
    print(f'# マンカラ・ベーシック分析結果（各穴{meta["initial"]}石・R1）\n')
    print(f'乱数種 {meta["seed"]} / 各模擬方策 {meta["games_per_policy"]}対局 / 到達一覧1層 {meta["reach_samples"]} 抽出上限 / 序盤 {meta["depth"]} 着手。')
    print(f'\n表目録 SHA-256: `{meta["table_manifest_sha256"]}`\n')
    if meta['initial']!='4':print('**試験用の初期盤であり、通常の48石の結論ではない。**\n')
    print('## 1. 厳密な序盤\n')
    print(f'表による最善手同士の勝者: {"先手" if root["winner_seat"]=="1" else "後手"}。初手の勝ち手: {root["winning_moves"]}。')
    print('\n初期盤から先手の最初の手番が終わるまでの全着手列（連続着手を含む）。以後は双方が最善手を選ぶとした勝敗。')
    print('\n| 初回手番の着手列 | 先手が勝てるか（以後最善） | 次の手番 |\n|---|---|---|')
    for r in read('first_turn.tsv'):
        if r['status']=='completed':print(f'| {r["path"]} | {"勝" if r["first_player_win_if_optimal_after"]=="1" else "負"} | {r["seat_after"]} |')
    print('\n`opening_strategy.tsv` は勝つ側が右端の勝ち手を選んだときの相手の全応手を指定の深さまで網羅する。最短勝ちを選んだとは限らない。')
    print('\n## 2. 局面の種類ごとの攻略の目安（到達可能局面・模擬対局・終盤全数）\n')
    print('勝ち手が存在する局面だけを正答率の分母にする。合法手が1つの局面や、どの合法手を選んでも勝てる局面も含むため、特に終盤では高い率がそのまま勝ち手を選び分ける力を表すわけではない。抽出は1層ごと（表の「抽出数」は全数集計の場合も含む件数）。95%区間は個別（多重比較補正なし）。全数は区間の両端が同じ。\n')
    print('目安は全8種類のうち右端・連続優先・安全複合の3種類を抜粋したもの（上位3種類ではない）。全8種類の値は `heuristics.tsv`、定義は `analysis/README.md` の4章を参照。連続優先（`extra_right`）はゴールで終わる着手を優先し、同じ評価なら右端を選ぶ。\n')
    print('ここで目安の「連続着手」は最後の石がどちらかのゴールに入る手を数える（その手で自陣が空になって勝って終わる手も含む。ルール上、実際にはもう一度指さない）。「相手の連続穴を減らす」（`avoid_reply_extra`）や安全複合の相手の連続穴数も同じ数え方で、相手に手番を渡さない手は相手の連続穴数を0とする。`trap_stats.tsv` の `extra_moves`（連続の穴の数ごとの集計）もこの定義。\n')
    print('末尾の追加列は勝ち手と負け手が混在する局面（0 < 勝ち手数 < 合法手数）だけの正答数/件数を、右端・連続優先・安全複合の順で示す。0/0 は該当局面なし（0%ではない）。`trap_stats.tsv` の合法手数・勝ち手数の別々の度数と安全複合の誤答数から一意に確定する層、および小表から補足全数集計した `endgame_all` の2〜8石に限って併記する。その他は「未集計」。標本の件数であり、模擬対局や復元抽出では同じ盤の重複を含みうる。模擬対局では方策によって現れやすい盤が異なるため、同じ石数でも局面の均等な集計とは正答率が大きく異なりうる。\n')
    ss=read('sample_stats.tsv'); hs=read('heuristics.tsv'); rs=read('random_baseline.tsv')
    by={(r['source'],r['n'],r['rule']):r for r in hs}; rb={(r['source'],r['n']):r for r in rs}
    traps={(r['source'],r['n'],r['feature'],int(r['feature_value'])):
           (int(r['winning_n']),int(r['combo_errors']))
           for r in read('trap_stats.tsv') if r['feature'] in ('legal_moves','winning_moves')}
    endgame={r['n']:r for r in read_tsv(Path(__file__).with_name('endgame_choice.tsv'))}
    for source in ('reach_uniform','walk_random','walk_mixed','endgame_all'):
        data=[r for r in ss if r['source']==source and int(r['sample_n'])>0]
        if not data:continue
        print(f'### {source}\n')
        print(POPULATIONS[source]+'\n')
        print('| 石数 | 抽出数 | 勝局面数 | 勝ち手1通り（勝局面中） | 右端 | 連続優先 | 安全複合 [95%区間] | 無作為手の期待正答 | 選び分けの正答数/件数（右端・連続・安全） |\n|---:|---:|---:|---:|---:|---:|---:|---:|---|')
        for r in data:
            n=r['n']; h=lambda rule:by[source,n,rule]
            choice=choice_text(choice_counts(r,h,traps,endgame))
            print(f'| {n} | {r["sample_n"]} | {r["winning_n"]} | {pct(r["unique_given_win"])} | {pct(h("rightmost")["accuracy_given_win"])} | {pct(h("extra_right")["accuracy_given_win"])} | {line(h("finish_safe_extra_own"),"accuracy_given_win","lo95","hi95")} | {pct(rb[source,n]["expected_accuracy_given_win"])} | {choice} |')
        print()
    print('## 3. 先後の比較（模擬対局）\n')
    for r in read('seat_stats.tsv'):
        print(f'- {r["source"]}: 先手 {r["first_wins"]}/{r["games"]}、先手勝率 {line(r,"first_win_rate","lo95","hi95")}。')
    print('\n模擬方策の勝率であって、人間の実測勝率でも最善手の勝率でもない。\n')
    print('## 4. 終盤の確実な規則\n')
    print(f'両陣の合計{meta["endgame"]}石以下の、到達可能性を問わない全非終局を石数ごとに集計。\n')
    print('| 石数 | 非終局全数 | 勝局面 | この手番で上がれる | 全手が相手の即手番上がりを許す | 2規則では判定不能 |\n|---:|---:|---:|---:|---:|---:|')
    for r in read('endgame_rules.tsv'):
        if int(r['positions']):print('| '+' | '.join(r[k] for k in ('n','positions','wins','finish_this_turn_positions','all_moves_pass_to_opponent_finish_positions','undecided_by_two_certificates'))+' |')
    scope=f'両陣の合計{meta["endgame"]}石以下・自陣1〜3石・相手陣1石以上（到達可能性を問わない）'
    if read('endgame_patterns.tsv'):
        print(f'\n`endgame_patterns.tsv` には、{scope}の範囲で、自陣の穴配置と相手の総石数ごとの全数勝敗集計がある。')
    else:
        print(f'\n`endgame_patterns.tsv`：該当なし（対象範囲：{scope}）。')
    print('\n## 5. 練習問題の候補\n')
    print('`mistakes.tsv` から安全複合が負け手を選び、勝ち手が1つだけある局面を選抜。終盤全数より到達抽出・模擬対局の例を優先し、その中では石の多い例を先に、同じ盤を除いて最大8件を掲載する。子どもや他の人が実際に間違えた頻度を示すものではない。両陣の数字はそれぞれの持ち主から見た穴1〜6（左から右）の順。\n')
    print('| 出所 | 石数 | 自陣 | 相手陣 | 安全複合が選んだ負け手 | 勝ち手 |\n|---|---:|---|---|---:|---|')
    examples=[r for r in read('mistakes.tsv') if r['rule']=='finish_safe_extra_own' and len(r['winning_moves'].split(','))==1]
    examples.sort(key=lambda r:(r['source']=='endgame_all',-int(r['n'])))
    seen=set()
    for r in examples:
        key=r['A_row'],r['B_row']
        if key in seen:continue
        seen.add(key);print(f'| {r["source"]} | {r["n"]} | {r["A_row"]} | {r["B_row"]} | {r["chosen_losing_move"]} | {r["winning_moves"]} |')
        if len(seen)>=8:break
    print('\n## 6. 公開時の注意\n\n全局面の正確な石数・偏り別集計は `population.tsv` / `population_layers.tsv`。これは目録の勝ち数の集計であって全局面の局所整合検証ではない。到達一覧を均等に抽出した値、模擬対局の条件付き分布、全局面の集計を混ぜない。目安の正答率は1着手単位であり、対局の勝率と同一ではない。')


if __name__ == '__main__':
    main()
