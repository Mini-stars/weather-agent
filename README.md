[English](README.en.md) | 简体中文
# Weather Agent

基于 Python、Ollama 和 LLM Function Calling 实现的轻量级天气工具 Agent。

## 1. 项目介绍

Weather Agent 是一个在学习 AI Agent 开发过程中构建的小型智能体项目，旨在实践 Function Calling、工具执行、Agent Loop、异常处理与自动化测试等核心技术。

项目支持使用自然语言请求查询指定城市的模拟天气，以及进行摄氏度和华氏度转换。

LLM 负责理解用户请求、生成工具调用请求及最终回答；Python Agent 负责工具参数验证、工具执行、异常处理和多轮对话控制。

**注意：** 本项目尚未接入真实天气 API，所有天气数据均为预设的模拟数据，主要用于验证 AI Agent 的执行流程与工程实现。

## 2. 核心功能

- **自然语言交互**：通过 LLM 理解用户的天气查询与温度转换请求。
- **Function Calling**：支持 `get_weather` 和 `convert_temperature` 两种 Python 工具。
- **Agent Loop**：支持多轮 LLM 请求与工具调用。
- **工具安全验证**：通过工具白名单和参数校验，拒绝未知工具及非法参数。
- **异常处理**：捕获工具执行时的 `TimeoutError`，向 LLM 返回结构化错误信息。
- **执行轮次限制**：通过 `max_steps` 控制最大模型请求轮次。
- **自动化测试**：使用 Python `unittest` 和 Mock 验证工具功能、Agent Loop 及异常恢复流程。

## 3. 技术架构与执行流程

### 3.1 整体执行流程

1. 用户的问题传入 `run_agent()`，程序构建包含系统指令和用户问题的 `messages`。
2. Agent 调用 LLM，由模型决定是否需要调用工具。
3. 如果 LLM 返回工具调用请求，Agent 解析工具名称及参数。
4. `execute_tool()` 验证工具名称与参数，执行对应的 Python 函数。
5. Agent 使用 `json.dumps()` 将执行结果转换为 JSON 字符串，并以 `tool` 角色加入 `messages`，同时保留对应的 `tool_call_id`。
6. 下一轮模型请求携带更新后的 `messages`，让 LLM 获取工具执行结果。
7. 当模型不再请求工具，并生成完整、非空的最终回答时，Agent 返回答案并结束循环。

如果模型未生成有效回答，或在最大允许轮次仍要求继续调用工具，程序将抛出异常并终止执行。

### 3.2 Agent Loop 设计

LLM 第一次响应可能返回工具调用请求，而不是最终答案。因此，Agent 需要在工具执行后再次请求模型，使其能够根据工具结果决定下一步操作。

项目通过 `for` 循环实现多轮交互，并使用 `max_steps` 限制模型请求轮次，防止无限循环。

### 3.3 工具调用与异常处理

项目目前包含两个主要工具：

| 工具 | 功能 |
|---|---|
| `get_weather` | 查询预设城市的模拟摄氏温度 |
| `convert_temperature` | 在摄氏度和华氏度之间进行数值转换 |

工具调用由 `execute_tool()` 统一分发，并对工具名称和参数进行验证。

当工具执行抛出 `TimeoutError` 时，Agent 会捕获异常，并将错误信息转换为结构化数据，例如：

```json
{
  "error": "timeout",
  "message": "天气服务超时",
  "retry_hint": "请重新尝试"
}
```

错误信息随后被加入 `messages`，供下一轮 LLM 请求使用。

本项目通过 Mock 测试验证了超时后再次调用工具并成功返回结果的场景。

需要注意：`retry_hint` 只是提供给 LLM 的提示，当前项目没有实现独立的、固定次数的自动重试策略。

## 4. 项目结构

```text
weather-agent/
├── agent.py           # Agent 核心逻辑和 Python 工具
├── evaluate.py        # Agent 评测脚本
├── eval_cases.json    # 评测案例数据
├── test_agent.py      # 工具功能单元测试
├── test_loop.py       # Agent Loop 与 Mock 测试
├── requirements.txt   # Python 第三方依赖
└── README.md          # 项目说明文档
```

## 5. 快速开始

### 5.1 环境要求

- Python 3.11
- Ollama
- 本地模型：`qwen2.5:3b`
- OpenAI Python SDK：`3.46.0`

以下操作以 Windows PowerShell 为例。

### 5.2 安装 Python 依赖

进入 `weather-agent` 项目目录。

创建虚拟环境：

```powershell
python -m venv .venv
```

激活虚拟环境：

```powershell
.\.venv\Scripts\Activate.ps1
```

安装项目依赖：

```powershell
python -m pip install -r requirements.txt
```

### 5.3 安装并配置 Ollama

从 [Ollama 官网](https://ollama.com/download)下载安装 Ollama。

下载本项目使用的模型：

```powershell
ollama pull qwen2.5:3b
```

查看已安装的模型：

```powershell
ollama list
```

确保 Ollama 服务正在运行。

如果服务没有启动，可以在终端执行：

```powershell
ollama serve
```

如果 Ollama 已在后台运行，则无需重复启动。

本项目通过 OpenAI 兼容 API 连接本地 Ollama：

```python
client = OpenAI(
    base_url="http://localhost:11434/v1",
    api_key="ollama"
)
```

这里的 `api_key="ollama"` 是本地 Ollama 连接使用的占位值，不是真实的云端 API 密钥。

### 5.4 运行 Weather Agent

在项目目录中执行：

```powershell
python agent.py
```

当前程序入口使用固定的演示问题：

```python
run_agent("请查询台北的模拟气温。")
```

示例运行结果：

```text
===== 第 1 轮 =====
模型选择： get_weather
工具参数： {'unit': 'celsius', 'city': '台北'}
工具执行结果： {'city': '台北', 'temperature': 25, 'unit': 'celsius'}

===== 第 2 轮 =====
最终回答： 台北的模拟气温是25摄氏度。
本次模型共进行2次请求
```

LLM 实际生成的回答文字、工具调用 ID 和请求轮数可能有所不同。

当前命令默认演示固定问题，并非交互式命令行应用。如需修改查询内容，可以在 `agent.py` 的程序入口中调整传入 `run_agent()` 的问题。

## 6. 测试与评测

### 6.1 自动化单元测试

项目使用 Python 内置的 `unittest` 框架，并通过 Mock 模拟 LLM 响应和工具调用行为。

在项目目录执行：

```powershell
python -m unittest discover -v
```

当前项目包含 **16 项自动化测试**，涵盖：

- 模拟天气查询
- 温度单位转换
- 工具白名单及参数验证
- Agent Loop 正常结束
- 最大执行轮次限制
- 无效模型回答处理
- 工具错误处理
- `TimeoutError` 异常恢复
- 工具消息与 `tool_call_id` 验证

最近一次完整回归测试结果：

```text
Ran 16 tests

OK
```

### 6.2 Agent 评测

项目还提供了基于预设案例的评测脚本。

在 Ollama 服务正常运行并准备好模型后，执行：

```powershell
python evaluate.py
```

该脚本读取 `eval_cases.json` 中的测试问题，运行 Agent 并输出相关结果，辅助检查工具选择和回答表现。

与使用 Mock 的单元测试不同，此评测需要实际调用本地 LLM。

## 7. 项目限制

本项目当前主要用于学习和验证 AI Agent 开发流程，存在以下限制：

- **非实时天气**：没有接入真实天气服务，不能用于查询实际天气。
- **模拟数据范围有限**：广州、台北、北京使用预设温度；其他城市使用默认模拟温度 20°C。
- **本地模型依赖**：运行 Agent 需要本地 Ollama 服务和指定模型。
- **非交互式启动入口**：目前 `python agent.py` 执行的是固定演示问题。
- **异常恢复能力有限**：工具超时后会将错误信息交给 LLM，但不保证模型一定重试或最终成功。

## 8. 后续改进方向

- 接入真实天气 API，替换模拟天气数据。
- 增加命令行交互或 Web API 接口。
- 完善超时重试策略和错误日志。
- 扩展评测案例，提高异常场景覆盖率。
- 探索 Agent 的部署与服务化。

---

本项目是一个用于实践 AI Agent 核心机制的学习型工程项目，重点在于工具调用、多轮执行、输入验证、异常处理以及自动化测试。