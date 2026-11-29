"""Throwaway research observations: no product transform implementation."""
import ast
import json
from pathlib import Path

sample = "\u00e9 = 1; completion(model='mock', messages=[])  # preserve me\r\n"
tree=ast.parse(sample)
call=next(node for node in ast.walk(tree) if isinstance(node,ast.Call))
segment=ast.get_source_segment(sample,call)
assert segment == "completion(model='mock', messages=[])"
assert sample[call.col_offset:call.end_col_offset] != segment
reprinted=ast.unparse(tree)
assert '# preserve me' not in reprinted
messages=[]
def gateway(**kwargs):
    messages.append(kwargs)
wrapper_source="def wrapper(prompt):\n    return gateway(model='mock', messages=[{'role':'user','content':prompt}])\n"
exec(compile(wrapper_source,'<controlled-research-fixture>','exec'),globals())
wrapper('first')
wrapper('second')
assert messages[0] != messages[1]
assert len([n for n in ast.walk(ast.parse(wrapper_source)) if isinstance(n,ast.Call)]) == 1
x={'b':1,'a':2}
y={'a':2,'b':1}
assert json.dumps(x) != json.dumps(y)
assert json.dumps(x,sort_keys=True) == json.dumps(y,sort_keys=True)
result={
'kind':'local language experiment; no provider calls',
'python':'3.14.8',
'checks': {'ast_offsets_are_utf8_bytes': True,'unparse_discards_comments':True,'same_source_call_different_runtime_prompts':True,'json_default_depends_on_insertion_order':True,'json_sort_keys_equal_for_string_keys':True},
'limitations':'Controlled synthetic examples only. Does not establish provider cache behavior or prove any arbitrary transform safe.'
}
print(json.dumps(result,indent=2))
Path(__file__).with_suffix('.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
