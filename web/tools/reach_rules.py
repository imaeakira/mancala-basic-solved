"""Validate the R3 census and pack its integer counts for the adult site."""
import csv

FIELDS = '''positions winning_n finish_any_n immediate_any_n unsafe_any_n finish_moves_n unsafe_moves_n finish_and_unsafe_n no_finish_unsafe_any_n all_unsafe_n neither_n rule2_resolves_n rule2_still_mixed_n rule2_still_all_lose_n no_finish_losing_remains_n rule2_filtered_losing_remains_n legal_moves_n winning_moves_n losing_moves_n no_finish_losing_moves_n no_finish_unsafe_moves_n random_units60 rule1_random_units60 rules_random_units60 rightmost_correct_n rule1_rightmost_correct_n rules_rightmost_correct_n rule2_rightmost_changed_n rule2_rightmost_gain_n finish_extra_own_correct_n no_safe_composite_correct_n finish_safe_extra_own_correct_n safety_changed_n safety_gain_n safety_loss_n reply_tiebreak_gain_n reply_tiebreak_loss_n composite_gain_n composite_loss_n'''.split()
COLUMNS = ['n'] + [p+'_'+f for p in ('all','choice') for f in FIELDS]
CATEGORIES = ['rule1_choice','rule1_chain_only_choice','rule2_resolves_choice','rule2_still_mixed_choice','neither_choice','all_unsafe','rule2_still_all_lose','finish_and_unsafe_choice']


def require(ok, message):
    if not ok:
        raise ValueError('reach_rules: '+message)


def read(path, columns):
    with path.open(encoding='utf-8', newline='') as f:
        reader=csv.reader(f,delimiter='\t')
        require(next(reader)==columns, str(path)+' header')
        rows=[]
        for row in reader:
            require(len(row)==len(columns) and all(v.isascii() and v.isdecimal() for v in row),str(path)+' integer row')
            rows.append(list(map(int,row)))
        return rows


def validate(r, where):
    for prefix in ('all_','choice_'):
        a={k:r[prefix+k] for k in FIELDS}; N=a['positions']; F=a['finish_any_n']; U=a['no_finish_unsafe_any_n']
        eq=lambda x,y:require(x==y,where+' '+prefix+' identity')
        le=lambda x,y:require(x<=y,where+' '+prefix+' bounds')
        eq(F+U+a['neither_n'],N)
        eq(a['unsafe_any_n'],a['finish_and_unsafe_n']+U)
        le(a['immediate_any_n'],F);le(F,a['winning_n']);le(a['winning_n'],N);le(a['finish_and_unsafe_n'],F)
        eq(U,sum(a[k] for k in ('all_unsafe_n','rule2_resolves_n','rule2_still_mixed_n','rule2_still_all_lose_n')))
        eq(a['rule2_filtered_losing_remains_n'],a['rule2_still_mixed_n']+a['rule2_still_all_lose_n'])
        le(a['rule2_filtered_losing_remains_n'],a['no_finish_losing_remains_n']);le(a['no_finish_losing_remains_n'],N-F)
        eq(a['legal_moves_n'],a['winning_moves_n']+a['losing_moves_n']);le(N,a['legal_moves_n']);le(a['legal_moves_n'],6*N)
        le(a['finish_moves_n'],a['winning_moves_n']);le(a['unsafe_moves_n'],a['losing_moves_n']);le(a['no_finish_unsafe_moves_n'],a['no_finish_losing_moves_n']);le(a['no_finish_losing_moves_n'],a['losing_moves_n'])
        require(a['random_units60']<=a['rule1_random_units60']<=a['rules_random_units60']<=60*N,where+' random')
        require(a['rightmost_correct_n']<=a['rule1_rightmost_correct_n']<=a['rules_rightmost_correct_n']<=N,where+' rightmost')
        eq(a['rules_rightmost_correct_n'],a['rule1_rightmost_correct_n']+a['rule2_rightmost_gain_n']);le(a['rule2_rightmost_gain_n'],a['rule2_rightmost_changed_n'])
        eq(a['safety_loss_n'],0);le(a['safety_gain_n'],a['safety_changed_n']);le(a['safety_changed_n'],N)
        eq(a['finish_safe_extra_own_correct_n']-a['no_safe_composite_correct_n'],a['safety_gain_n']-a['safety_loss_n'])
        eq(a['no_safe_composite_correct_n']-a['finish_extra_own_correct_n'],a['reply_tiebreak_gain_n']-a['reply_tiebreak_loss_n'])
        eq(a['finish_safe_extra_own_correct_n']-a['finish_extra_own_correct_n'],a['composite_gain_n']-a['composite_loss_n'])
        if prefix=='choice_':
            eq(a['winning_n'],N);eq(a['all_unsafe_n'],0);eq(a['rule2_still_all_lose_n'],0)
    for f in FIELDS: require(r['choice_'+f]<=r['all_'+f],where+' subset '+f)


def read_reach_rules(folder, r2path, reach_choice):
    require((folder/'r2_layers.tsv').read_bytes()==r2path.read_bytes(),'R2 bytes differ')
    rows=read(folder/'layers.tsv',COLUMNS)
    require([r[0] for r in rows]==list(range(49)),'layers missing')
    blocks=read(folder/'blocks.tsv',['n','A','B']+COLUMNS[1:]); sums=[[0]*78 for _ in rows]; seen=set()
    for n,A,B,*values in blocks:
        require(2<=n<=48 and A>0 and B>0 and A+B==n and (n,A,B) not in seen,'invalid block')
        seen.add((n,A,B));validate(dict(zip(COLUMNS,[n,*values])),f'block {n}/{A}/{B}')
        sums[n]=[a+b for a,b in zip(sums[n],values)]
    require(seen=={(n,A,n-A) for n in range(2,49) for A in range(1,n)},'missing blocks')
    for row,ref in zip(rows,reach_choice['rows']):
        n=row[0];r=dict(zip(COLUMNS,row));c=dict(zip(reach_choice['columns'],ref));validate(r,f'layer {n}')
        require(row[1:]==sums[n],f'layer {n} != blocks')
        for prefix,stem in [('all_',''),('choice_','choice_')]:
            require(r[prefix+'positions']==c['positions' if not stem else 'choice_n'],f'layer {n} population')
            require(r[prefix+'winning_n']==c['winning_n' if not stem else 'choice_n'],f'layer {n} winning')
            for f in ('rightmost','finish_extra_own','finish_safe_extra_own'):
                require(r[prefix+f+'_correct_n']==c[f+'_'+stem+'correct_n'],f'layer {n} {f}')
            require(r[prefix+'random_units60']==c['random_win_units60' if not stem else 'random_choice_units60'],f'layer {n} random')
    examples=[]; keys=set()
    with (folder/'examples.tsv').open(encoding='utf-8',newline='') as f:
        reader=csv.DictReader(f,delimiter='\t')
        require(reader.fieldnames==['n','A','B','category','id','own_row','opponent_row','legal_mask','win_mask','finish_mask','unsafe_mask','immediate_mask'],'example header')
        for r in reader:
            n,A,B=(int(r[k]) for k in ('n','A','B')); cat=r['category'];p=[int(v) for k in ('own_row','opponent_row') for v in r[k].split(',')];L,W,F,U,I=(int(r[k]) for k in ('legal_mask','win_mask','finish_mask','unsafe_mask','immediate_mask'))
            require(2<=n<=8 and len(p)==12 and min(p)>=0 and sum(p[:6])==A and sum(p[6:])==B and A+B==n and A*B>0,'example board')
            require(cat in CATEGORIES and (n,cat) not in keys,'example category');keys.add((n,cat))
            require(L==sum(1<<i for i in range(6) if p[i]) and not W&~L and not F&~W and not U&~(L^W) and not I&~F,'example masks')
            C=0<W<L; remain=L&~U
            valid={'rule1_choice':C and F,'rule1_chain_only_choice':C and F and not I,'rule2_resolves_choice':C and not F and U and remain==W,'rule2_still_mixed_choice':C and not F and U and remain!=W,'neither_choice':C and not F and not U,'all_unsafe':U==L,'rule2_still_all_lose':not W and not F and U and remain,'finish_and_unsafe_choice':C and F and U}
            require(valid[cat],'example category mismatch')
            examples.append([n,cat,p,L,W,F,U,I])
    total=[sum(row[i] for row in rows) for i in range(1,len(COLUMNS))]
    return dict(columns=COLUMNS,rows=rows,total=[-1,*total],examples=examples)
