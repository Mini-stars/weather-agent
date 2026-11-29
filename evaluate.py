
import json
import agent

with open ("eval_cases.json","r",encoding="utf-8") as file:
    cases = json.load(file)
for case in cases:
    print("案例编号：",case["id"],"\n")
    print( "问题：" ,case["question"],"\n")
    print("预期结果：" ,case["expected_result"],"\n")
    print("预期单位：",case["expected_unit"])
    result = agent.run_agent(case["question"])
    print("接收到的返回值：",result)
    print("返回值类型：",type(result))