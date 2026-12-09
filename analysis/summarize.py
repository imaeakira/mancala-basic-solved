#!/usr/bin/env python3
"""Generate a compact Japanese report from completed TSV output (no external packages)."""
import csv
import sys
from pathlib import Path

p=Path(sys.argv[1]) if len(sys.argv)==2 else None
if p is None or not (p/'COMPLETE').is_file():
    raise SystemExit('使い方: python3 summarize.py 完了した結果ディレクトリ（COMPLETE 必須）')
def read(f):
    with (p/f).open() as x:return list(csv.DictReader(x,delimiter='\t'))
def pct(x):return '—' if x=='NA' else f'{float(x):.1%}'
def line(r,k,lo,hi):return f'{pct(r[k])} [{pct(r[lo])}, {pct(r[hi])}]' if r[k]!='NA' else '—'
meta={r['key']:r['value'] for r in read('run.tsv')}
root=read('opening_root.tsv')[0]
print(f'# マンカラ・ベーシック分析結果（各穴{meta["initial"]}石・R1）\n')
print(f'乱数種 {meta["seed"]} / 各模擬方策 {meta["games_per_policy"]}対局 / 到達一覧1層 {meta["reach_samples"]} 抽出上限 / 序盤 {meta["depth"]} 着手。')
print(f'\n表目録 SHA-256: `{meta["table_manifest_sha256"]}`\n')
if meta['initial']!='4':print('**試験用の初期盤であり、通常の48石の結論ではない。**\n')
print('## 1. 厳密な序盤\n')
print(f'表による最善手同士の勝者: {"先手" if root["winner_seat"]=="1" else "後手"}。初手の勝ち手: {root["winning_moves"]}。')
print('\n| 初回手番の着手列 | 先手が勝てるか（以後最善） | 次の手番 |\n|---|---|---|')
for r in read('first_turn.tsv'):
    if r['status']=='completed':print(f'| {r["path"]} | {"勝" if r["first_player_win_if_optimal_after"]=="1" else "負"} | {r["seat_after"]} |')
print('\n`opening_strategy.tsv` は勝つ側が右端の勝ち手を選んだときの相手の全応手を指定の深さまで網羅する。最短勝ちを選んだとは限らない。')
print('\n## 2. 対局で現れる局面での目安\n')
print('勝ち手が存在する局面だけを正答率の分母にする。抽出は1層ごと、95%区間は個別（多重比較補正なし）。全数は区間の両端が同じ。\n')
ss=read('sample_stats.tsv'); hs=read('heuristics.tsv'); rs=read('random_baseline.tsv')
by={(r['source'],r['n'],r['rule']):r for r in hs}; rb={(r['source'],r['n']):r for r in rs}
for source in ('reach_uniform','walk_random','walk_mixed','endgame_all'):
    data=[r for r in ss if r['source']==source and int(r['sample_n'])>0]
    if not data:continue
    print(f'### {source}\n')
    print('| 石数 | 抽出数 | 勝局面数 | 勝ち手1通り（勝局面中） | 右端 | 連続優先 | 安全複合 [95%区間] | 無作為手の期待正答 |\n|---:|---:|---:|---:|---:|---:|---:|---:|')
    for r in data:
        n=r['n']; h=lambda rule:by[source,n,rule]
        print(f'| {n} | {r["sample_n"]} | {r["winning_n"]} | {pct(r["unique_given_win"])} | {pct(h("rightmost")["accuracy_given_win"])} | {pct(h("extra_right")["accuracy_given_win"])} | {line(h("finish_safe_extra_own"),"accuracy_given_win","lo95","hi95")} | {pct(rb[source,n]["expected_accuracy_given_win"])} |')
    print()
print('## 3. 先後の比較（模擬対局）\n')
for r in read('seat_stats.tsv'):
    print(f'- {r["source"]}: 先手 {r["first_wins"]}/{r["games"]}、先手勝率 {line(r,"first_win_rate","lo95","hi95")}。')
print('\n模擬方策の勝率であって、人間の実測勝率でも最善手の勝率でもない。\n')
print('## 4. 終盤の確実な規則\n')
print('| 石数 | 非終局全数 | 勝局面 | この手番で上がれる | 全手が相手の即手番上がりを許す | 2規則では判定不能 |\n|---:|---:|---:|---:|---:|---:|')
for r in read('endgame_rules.tsv'):
    if int(r['positions']):print('| '+' | '.join(r[k] for k in ('n','positions','wins','finish_this_turn_positions','all_moves_pass_to_opponent_finish_positions','undecided_by_two_certificates'))+' |')
print('\n`endgame_patterns.tsv` には自陣3石以下の穴配置と相手の総石数ごとの完全な勝敗集計がある。')
print('\n## 5. 練習問題の候補\n')
print('| 出所 | 石数 | 自陣 | 相手陣 | 目安の誤答 | 勝ち手 |\n|---|---:|---|---|---:|---|')
examples=[r for r in read('mistakes.tsv') if r['rule']=='finish_safe_extra_own' and len(r['winning_moves'].split(','))==1]
examples.sort(key=lambda r:(r['source']=='endgame_all',-int(r['n'])))
seen=set()
for r in examples:
    key=r['A_row'],r['B_row']
    if key in seen:continue
    seen.add(key);print(f'| {r["source"]} | {r["n"]} | {r["A_row"]} | {r["B_row"]} | {r["chosen_losing_move"]} | {r["winning_moves"]} |')
    if len(seen)>=8:break
print('\n## 6. 公開時の注意\n\n全局面の正確な石数・偏り別集計は `population.tsv` / `population_layers.tsv`。これは目録の勝ち数の集計であって全局面の局所整合検証ではない。到達一覧を均等に抽出した値、模擬対局の条件付き分布、全局面の集計を混ぜない。目安の正答率は1着手単位であり、対局の勝率と同一ではない。')
