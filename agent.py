
import json
from openai import OpenAI

client = OpenAI(
    base_url="http://localhost:11434/v1",
    api_key="ollama"
)


# 工具一：模拟天气
def get_weather(city, unit):
    if unit != "celsius":
        raise ValueError("只接受摄氏温度")

    temperatures = {
        "广州": 28,
        "台北": 25,
        "北京": 18
    }

    temperature = temperatures.get(city, 20)

    return {
        "city": city,
        "temperature": temperature,
        "unit": unit
    }


def convert_temperature(value, unit):
    if type(value) not in (int, float):
        raise ValueError("温度必须是数字")

    if unit == "celsius":
        return value * 9 / 5 + 32
    elif unit == "fahrenheit":
        return (value - 32) * 5 / 9
    else:
        raise ValueError("不支持的温度单位")




# 向模型说明有哪些可用工具
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "查询城市的模拟气温，不提供真实天气",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {"type": "string"},
                    "unit": {
                        "type": "string",
                        "enum": ["celsius"]
                    }
                },
                "required": ["city", "unit"],
                "additionalProperties": False
            }
        }
    }

]


TOOLS.append({
    "type": "function",
    "function": {
        "name": "convert_temperature",
        "description": (
            "将摄氏温度换算成华氏温度。"
            "当用户要求天气温度转换时，"
            "应先获取天气工具返回的摄氏温度。"
        ),
        "parameters": {
            "type": "object",
            "properties":{
                "value": {"type": "number"},
                "unit": {
                        "type": "string",
                        "enum": ["celsius","fahrenheit"]
                                }
                        },
            "required": ["value","unit"],
            "additionalProperties": False

        }
    }
})


# 检查并执行指定工具
def execute_tool(name, args):
    if not isinstance(args, dict):
        raise ValueError("工具参数必须是字典")


    if name == "get_weather":
        if (
            set(args) != {"city", "unit"}
            or not isinstance(args["city"], str)
            or not args["city"].strip()
            or args["city"] != args["city"].strip()
            or args["unit"] != "celsius"
        ):
            raise ValueError("天气工具参数不合法")

        return get_weather(
            args["city"],
            args["unit"]
        )


    elif name == "convert_temperature":

        if (
            set(args) != {"value","unit"}
            or type(args["value"]) not in (int, float)
            or not isinstance(args["unit"], str)
            or args["unit"] not in ["celsius","fahrenheit"]
        ):
            raise ValueError("温度转换参数不合法")

        return convert_temperature(
            args["value"],args["unit"]
        )

    else:
        raise ValueError(f"不允许调用工具：{name}")


MAX_STEPS = 3


def run_agent(question, max_steps=MAX_STEPS):
    if max_steps < 1:
        raise ValueError("max_steps 必须至少为 1")

    messages = [
        {
            "role": "system",
            "content": (
                "你是工具助手。天气数据均为模拟数据，"
                "回答天气时必须明确说明是模拟数据。"
                "数学问题只回答相关的计算结果。"
            )
        },
        {
            "role": "user",
            "content": question
        }
    ]

    for step in range(1, max_steps + 1):
        print(f"\n===== 第 {step} 轮 =====")

        response = client.chat.completions.create(
            model="qwen2.5:3b",
            messages=messages,
            tools=TOOLS,
            temperature=0
        )

        choice = response.choices[0]
        assistant = choice.message
        calls = assistant.tool_calls or []

        # 情况一：模型不再请求工具
        if not calls:
            answer = assistant.content or ""

            if (
                choice.finish_reason != "stop"
                or not answer.strip()
            ):
                raise RuntimeError(
                    "模型没有产生完整的最终回答"
                )

            print("最终回答：", answer)
            print(f"本次模型共进行{step}次请求")
            return answer

        # 情况二：最后一轮仍想调用工具
        if step == max_steps:
            raise RuntimeError(
                f"达到 MAX_STEPS={max_steps}，已停止"
            )

        # 保存模型提出的工具请求
        messages.append(
            assistant.model_dump(exclude_none=True)
        )

        # 执行本轮所有工具请求
        for call in calls:
            name = call.function.name
            args = json.loads(
                call.function.arguments
            )

            print("模型选择：", name)
            print("工具参数：", args)
            print("工具调用 ID：", call.id)


            # 复用上一课的白名单和参数验证
            try:
                result = execute_tool(name, args)
                print("工具执行结果：", result)
            except TimeoutError as e:
                result = {
                    "error":"timeout",
                    "message":str(e),
                    "retry_hint":"请重新尝试"
                }


            # 把结果交回模型

            tool_content = json.dumps(
                    result,
                    ensure_ascii=False
                )
            messages.append({
                "role": "tool",
                "tool_call_id": call.id,
                "content": tool_content
            })

if __name__ == "__main__":
    run_agent("请查询台北的模拟气温。")
