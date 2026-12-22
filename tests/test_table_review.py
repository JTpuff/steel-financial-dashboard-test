from scripts.table_review import classify

def test_candidates():
    x=classify([['项目','2025年','2024年'],['营业收入','100','90']], '合并利润表 单位：人民币万元')
    assert x['year_candidates']==['2024','2025']
    assert x['unit_candidate']=='人民币万元'
    assert x['scope_candidate']=='consolidated'
    assert x['review_required']

def test_unknown_never_guessed():
    x=classify([['Revenue','100']])
    assert x['scope_candidate'] is None and x['unit_candidate'] is None
