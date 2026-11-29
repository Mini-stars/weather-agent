
import json
import unittest

from types import SimpleNamespace
from unittest.mock import Mock, patch

import agent


# 模拟模型提出工具调用请求
def fake_tool_reply(name, args, call_id="call_test"):
    arguments = json.dumps(args, ensure_ascii=False)

    call = SimpleNamespace(
        id=call_id,
        function=SimpleNamespace(
            name=name,
            arguments=arguments
        )
    )

    message = Mock()
    message.tool_calls = [call]
    message.content = None

    message.model_dump.return_value = {
        "role": "assistant",
        "tool_calls": [
            {
                "id": call_id,
                "type": "function",
                "function": {
                    "name": name,
                    "arguments": arguments
                }
            }
        ]
    }

    return SimpleNamespace(
        choices=[
            SimpleNamespace(
                message=message,
                finish_reason="tool_calls"
            )
        ]
    )


# 模拟模型已经生成最终回答
def fake_final_reply(text):
    message = SimpleNamespace(
        tool_calls=None,
        content=text
    )

    return SimpleNamespace(
        choices=[
            SimpleNamespace(
                message=message,
                finish_reason="stop"
            )
        ]
    )


class TestAgentLoop(unittest.TestCase):

    def test_normal_stop(self):
        fake_response = fake_final_reply("你好")

        with patch.object(
            agent.client.chat.completions,
            "create",
            return_value=fake_response
        ) as mock_api:

            answer = agent.run_agent(
                "你好",
                max_steps=3
            )

        self.assertEqual(answer, "你好")
        self.assertEqual(mock_api.call_count, 1)

    def test_max_steps(self):
        fake_response = fake_tool_reply(
            "get_weather",
            {"city": "台北", "unit": "celsius"}
        )

        with patch.object(
            agent.client.chat.completions,
            "create",
            return_value=fake_response
        ) as mock_api:

            with self.assertRaisesRegex(
                RuntimeError,
                "MAX_STEPS"
            ):
                agent.run_agent(
                    "查询台北天气",
                    max_steps=1
                )

        self.assertEqual(mock_api.call_count, 1)


    def test_unknown_tool(self):
        fake_response = fake_tool_reply(
            "delete_file",
            {}
        )

        with patch.object(
            agent.client.chat.completions,
            "create",
            return_value=fake_response
        ):

            with self.assertRaisesRegex(
                ValueError,
                "不允许调用工具"
            ):
                agent.run_agent(
                    "删除文件",
                    max_steps=2
                )

    def test_error_recovery(self):
        replies = [
            fake_tool_reply(
                "get_weather",
                {"city": "台北", "unit": "celsius"},
                "call_fail"
            ),
            fake_tool_reply(
                "get_weather",
                {"city": "台北", "unit": "celsius"},
                "call_retry"
            ),
            fake_final_reply("台北的模拟气温是25°C")
        ]

        tool_results = [
            {
                "error": "simulated_timeout",
                "retry_hint": "可重试一次"
            },
            {
                "city": "台北",
                "temperature": 25,
                "unit": "celsius"
            }
        ]

        with patch.object(
            agent.client.chat.completions,
            "create",
            side_effect=replies
        ) as mock_api, patch.object(
            agent,
            "execute_tool",
            side_effect=tool_results
        ) as mock_tool:

            answer = agent.run_agent(
                "查询台北模拟气温",
                max_steps=4
            )

            messages = (
                mock_api.call_args_list[2]
                .kwargs["messages"]
            )

        self.assertEqual(
            answer,
            "台北的模拟气温是25°C"
        )
        self.assertEqual(mock_api.call_count, 3)
        self.assertEqual(mock_tool.call_count, 2)

        tool_messages = [
            m for m in messages
            if isinstance(m, dict)
            and m.get("role") == "tool"
        ]

        self.assertEqual(
            [m["tool_call_id"] for m in tool_messages],
            ["call_fail", "call_retry"]
        )

        self.assertEqual(
            json.loads(tool_messages[0]["content"])["error"],
            "simulated_timeout"
        )

        self.assertEqual(
            json.loads(tool_messages[1]["content"])["temperature"],
            25
        )

    def test_empty_answer(self):
        fake_response = fake_final_reply("")

        with patch.object(
            agent.client.chat.completions, "create",
            return_value=fake_response
        ) as mock_api:
            with self.assertRaisesRegex(
                RuntimeError,
                "模型没有产生完整的最终回答"
                    ):answer = agent.run_agent(
                                 "你好",
                                 max_steps=2)

        self.assertEqual(mock_api.call_count, 1)

    def test_timeout_recovery(self):
        replies =[
            fake_tool_reply(
                "get_weather",
                {"city": "台北", "unit": "celsius"},
                "call_timeout"
            ),
            fake_tool_reply(
                "get_weather",
                {"city":"台北","unit":"celsius"},
                "call_retry"
            ),
            fake_final_reply(
                "台北模拟气温是25°"
            )
                ]
        tool_results =[

            TimeoutError("天气服务超时"),

            {
                "city": "台北", "temperature": 25, "unit": "celsius"
            }
        ]
        with patch.object(
             agent.client.chat.completions,
                    "create",
                    side_effect=replies
        ) as mock_api,patch.object(
             agent,
                    "execute_tool",
                    side_effect=tool_results
        ) as mock_tool:
            answer = agent.run_agent("查询台北模拟天气", max_steps=3)

            self.assertEqual(answer, "台北模拟气温是25°")
            self.assertEqual(mock_tool.call_count,2)
            messages = mock_api.call_args_list[1].kwargs["messages"]
            print("第一次工具返回消息：", messages[3])
            error_data = json.loads(messages[3]["content"])
            self.assertEqual(error_data["error"],"timeout")
            self.assertEqual(messages[3]["tool_call_id"],"call_timeout")