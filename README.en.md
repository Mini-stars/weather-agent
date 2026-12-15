English | [简体中文](README.md)
# Weather Agent

A lightweight Python AI agent that uses Ollama and LLM function calling to demonstrate natural-language tool use, multi-round execution, validation, error handling, and automated testing.

The agent supports simulated weather queries and Celsius/Fahrenheit conversion. The LLM interprets requests, selects tools, and generates final answers. Python validates tool requests, executes functions, handles errors, and manages the agent loop.

**This is a learning and portfolio project.** Weather data is predefined, not live, and no real weather API is connected.

## Core features

- Natural-language weather and temperature-conversion requests.
- Function calling with two Python tools: `get_weather` and `convert_temperature`.
- Multiple rounds of LLM requests and tool execution.
- Tool allowlisting and argument validation to reject unknown tools and invalid parameters.
- Structured feedback to the LLM when a tool raises `TimeoutError`.
- A configurable `max_steps` limit on the number of model requests.
- Automated tests using Python `unittest` and mocks for tools, the agent loop, and error recovery.

## Architecture and execution flow

```mermaid
flowchart TD
    U[User request] --> M[Build messages]
    M --> L[Request LLM]
    L --> D{Tool calls requested?}
    D -->|Yes| V[Parse and validate tools and arguments]
    V --> T[Execute Python tool]
    T --> R[Append tool result or timeout feedback]
    R --> S{Model request limit reached?}
    S -->|No| L
    S -->|Yes| X[Raise error and terminate]
    D -->|No| A{Valid non-empty answer?}
    A -->|Yes| F[Return final answer]
    A -->|No| X
```

1. `run_agent()` builds a message list containing the system instructions and user request.
2. The LLM determines whether a tool is needed.
3. If tool calls are returned, the agent parses the tool names and arguments.
4. `execute_tool()` validates the requests and dispatches the corresponding Python functions.
5. Tool results are serialised using `json.dumps()` and added to `messages` with the `tool` role and matching `tool_call_id`.
6. The updated messages are passed to the LLM so it can use the tool results to decide what to do next.
7. The loop ends when the model returns a valid, non-empty final answer without requesting further tools.

A missing or invalid final answer, or exhaustion of the model-request limit while tool calls are still requested, causes the agent to raise an exception.

### Agent loop

The agent uses a `for` loop to manage multiple rounds. The `max_steps` parameter bounds the number of LLM requests and prevents unbounded execution.

### Tools and error handling

| Tool | Purpose |
| --- | --- |
| `get_weather` | Return a predefined simulated temperature in Celsius for a city. |
| `convert_temperature` | Convert between Celsius and Fahrenheit. |

`execute_tool()` centralises dispatch and validation. When a tool raises `TimeoutError`, the agent returns structured feedback to the model. The current implementation uses messages in Chinese, for example:

```json
{
  "error": "timeout",
  "message": "天气服务超时",
  "retry_hint": "请重新尝试"
}
```

The message indicates a weather service timeout and suggests trying again. The error is appended to the conversation for the next LLM request.

A mocked test verifies a scenario in which a subsequent tool call succeeds after a timeout. The `retry_hint` is only guidance for the model; the project does not implement a separate fixed-count retry policy or guarantee recovery.

## Project structure

```text
weather-agent/
├── agent.py           # Agent execution and Python tools
├── evaluate.py        # Case-based evaluation script
├── eval_cases.json    # Evaluation cases
├── test_agent.py      # Tool unit tests
├── test_loop.py       # Agent loop and mocked model tests
├── requirements.txt   # Python dependencies
└── README.md          # Project documentation
```

## Getting started (Windows / PowerShell)

### 1. Requirements

- Python 3.11
- [Ollama](https://ollama.com/download)
- Local model: `qwen2.5:3b`
- OpenAI Python SDK: `3.46.0` (see `requirements.txt`)

### 2. Install dependencies

Run from the repository directory:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### 3. Prepare the local model

```powershell
ollama pull qwen2.5:3b
ollama list
```

Make sure Ollama is running. If it is not, start the application or run:

```powershell
ollama serve
```

Do not start a second server if Ollama is already running.

The agent uses the OpenAI-compatible local API:

```python
client = OpenAI(
    base_url="http://localhost:11434/v1",
    api_key="ollama"
)
```

`api_key="ollama"` is a local placeholder, not a real cloud API key.

### 4. Run the agent

```powershell
python agent.py
```

The program entry point currently runs a fixed Chinese-language demonstration:

```python
run_agent("请查询台北的模拟气温。")
```

This asks for the simulated temperature in Taipei. An example of the original console output is shown below:

```text
===== 第 1 轮 =====
模型选择： get_weather
工具参数： {'unit': 'celsius', 'city': '台北'}
工具执行结果： {'city': '台北', 'temperature': 25, 'unit': 'celsius'}

===== 第 2 轮 =====
最终回答： 台北的模拟气温是25摄氏度。
本次模型共进行2次请求
```

In this example, the model requests the weather tool in round one, then produces the final answer in round two: Taipei's simulated temperature is 25°C. Wording, tool-call IDs, and the number of requests may vary between runs.

The entry point is not an interactive CLI. To try another query, change the argument passed to `run_agent()` in `agent.py`.

## Testing and evaluation

### Automated unit tests

```powershell
python -m unittest discover -v
```

The project contains 16 automated tests covering simulated weather queries, temperature conversion, tool allowlisting, argument validation, normal loop termination, execution limits, invalid model answers, tool errors, timeout recovery, and tool-message IDs. Model responses and tool behaviour are mocked where needed.

Recorded full regression result:

```text
Ran 16 tests

OK
```

### Case-based evaluation

With Ollama running and the model available:

```powershell
python evaluate.py
```

The script reads questions from `eval_cases.json`, executes the agent, and prints results for checking tool selection and answer behaviour. Unlike the mocked unit tests, this evaluation calls the local LLM.

## Known limitations

- The agent does not retrieve real-time weather data.
- Guangzhou, Taipei, and Beijing have predefined temperatures. Other cities receive a default simulated temperature of 20°C.
- Running the agent requires the specified local model and an active Ollama service.
- The default entry point executes a fixed question rather than an interactive session.
- Timeout feedback does not guarantee that the model will retry or successfully recover.

## Future improvements

Potential next steps include integrating a real weather API, adding an interactive CLI or web API, implementing a dedicated retry policy and improved logging, extending evaluation cases, and exploring deployment as a service. None of these are implemented in the current version.
