# ReAct Agent

一个基于 ReAct（Reasoning + Acting）模式的 AI Agent 实现，让 LLM 在执行行动前进行推理，然后根据观察结果继续迭代。

## 功能特性

- **ReAct 推理循环**：使用 XML 标签结构化思考、行动和观察
- **文件操作工具**：支持读取和写入文件
- **智能参数解析**：正确处理包含引号、换行等复杂内容的参数
- **可扩展工具系统**：轻松添加自定义工具

## 环境要求

- Python >= 3.12
- uv（推荐）或 pip

## 安装

```bash
# 使用 uv 安装依赖
uv sync

# 或使用 pip
pip install openai python-dotenv
```

## 配置

创建 `.env` 文件并设置环境变量：

```bash
OPENAI_API_KEY=your-api-key
OPENAI_BASE_URL=https://api.openai.com/v1  # 可选
```

## 使用方法

### 运行示例程序

```bash
# 运行贪吃蛇游戏生成示例
uv run main.py
```

### 代码示例

```python
from agent import ReActAgent, FileReader, FileWriter

# 创建工具集
tools = [
    FileReader("./output"),
    FileWriter("./output"),
]

# 创建 Agent
agent = ReActAgent(tools)

# 运行查询
answer = agent.run("请帮我创建一个贪吃蛇游戏")
```

### 添加自定义工具

```python
class MyTool(Tool):
    def __init__(self):
        super().__init__(
            name="my_tool",
            description="工具描述"
        )

    def call(self, *args, **kwargs):
        # 工具逻辑
        return "结果"
```

## 项目结构

```
.
├── agent.py          # 核心 Agent 实现
├── main.py           # 示例程序
├── output/           # 文件输出目录
├── pyproject.toml    # 项目配置
└── README.md
```

## 核心架构

### ReAct 推理循环

Agent 使用 XML 标签进行结构化推理：

```xml
<thought>思考当前情况，分析需要做什么</thought>
<action>工具名称(参数)</action>
<observation>工具返回的结果</observation>

<thought>总结思考</thought>
<answer>最终答案</answer>
```

### 工具调用格式

对于包含复杂内容（HTML、JavaScript、代码）的文件写入，使用三引号：

```xml
<action>write_file(game.html, """<!DOCTYPE html>
<html>
<body>
  <h1>Hello World</h1>
</body>
</html>""")</action>
```

## 常见问题

### Q: 为什么需要三引号包裹文件内容？

A: 文件内容可能包含单引号、双引号、换行符等特殊字符，使用三引号可以确保内容被正确解析。

### Q: 如何调整最大迭代次数？

A: 调用 `agent.run(query, max_iterations=15)` 修改 `max_iterations` 参数。

### Q: 支持哪些 LLM 模型？

A: 默认使用 `gpt-4o-mini`，可以在 `agent.py` 中修改为其他 OpenAI 兼容模型。

## 许可证

MIT
