
import unittest
import agent


class TestWeatherAgent(unittest.TestCase):

    # 测试 1：已知城市
    def test_weather_taipei(self):
        result = agent.get_weather("台北", "celsius")
        self.assertEqual(result["temperature"], 25)

    # 测试 2：未知城市采用模拟默认值
    def test_weather_default(self):
        result = agent.get_weather("上海", "celsius")
        self.assertEqual(result["temperature"], 20)

    # 测试 3：拒绝非法温度单位
    def test_weather_invalid_unit(self):
        with self.assertRaises(ValueError):
            agent.get_weather("台北", "kelvin")

    # 测试 4：摄氏度转换华氏度
    def test_celsius_conversion(self):
        result = agent.convert_temperature(
            25, "celsius"
        )
        self.assertAlmostEqual(result, 77.0)

    # 测试 5：只允许两个指定工具
    def test_tool_allowlist(self):
        tool_names = {
            tool["function"]["name"]
            for tool in agent.TOOLS
        }
        self.assertEqual(
            tool_names,
            {"get_weather", "convert_temperature"}
        )

    # 测试 6：未知工具不能被执行
    def test_unknown_tool(self):
        with self.assertRaises(ValueError):
            agent.execute_tool("delete_file", {})

    # 测试 7：华氏度转摄氏度
    def test_fahrenheit_conversion(self):
        result = agent.convert_temperature(
            68,"fahrenheit"
        )
        self.assertAlmostEqual(result,20)


    # 测试 8：检查温度转换 Schema 的必填字段
    def test_conversion_schema_required(self):
        schema = agent.TOOLS[1]["function"]["parameters"]

        self.assertEqual(
            set(schema["required"]),
            {"value", "unit"}
        )


    # 测试 9：通过工具派发函数执行温度转换
    def test_execute_temperature_conversion(self):
        args = {
            "value": 68,
            "unit": "fahrenheit"
        }

        result = agent.execute_tool(
            "convert_temperature",
            args
        )

        self.assertAlmostEqual(result, 20.0)


    # 测试 10：拒绝非法温度单位
    def test_reject_invalid_conversion_unit(self):
        args = {
            "value": 68,
            "unit": "kelvin"
        }

        with self.assertRaises(ValueError):
            agent.execute_tool(
                "convert_temperature",
                args
            )


if __name__ == "__main__":
    unittest.main()
