# CLAUDE.md

本文件为 Claude Code (claude.ai/code) 在此仓库中工作时提供指导。

## 项目概述

这是一个 **ReAct Agent** 实现（推理 + 行动模式）。Agent 使用 XML 标签来结构化思考、行动和观察，通过 LLM 推理结合工具执行来迭代解决问题。

## 运行项目

```bash
# 运行主程序（生成贪吃蛇游戏演示）
uv sync
uv run main.py

# 运行 agent.py 中的内置示例
uv run python agent.py
```

**必需的环境变量**（在 `.env` 文件中配置）：
- `OPENAI_API_KEY` - OpenAI API 密钥
- `OPENAI_BASE_URL` - 可选的自定义 API 地址

## 架构说明

### 核心组件 (agent.py)

**工具系统**
- `Tool` - 工具的抽象基类
- `FileReader` - 从基础目录读取文件
- `FileWriter` - 向基础目录写入文件

**ReActAgent 类**
- 使用 XML 标签进行推理循环：`<thought>`、`<action>`、`<observation>`、`<answer>`
- 维护与 OpenAI API 的对话历史
- 解析并执行来自 LLM 响应的工具调用

### 关键：write_file 的参数解析

`_parse_action` 方法对 `write_file` 有特殊处理，因为它经常接收复杂的多行内容（HTML、JavaScript 等）且包含混合引号：

1. 使用 `_find_first_comma_outside_quotes` 定位文件名/内容的分隔符
2. 支持三引号字符串（`"""` 或 `'''`）来处理包含嵌入引号/换行的内容
3. 回退到单引号/双引号解析
4. 处理转义序列（`\n`、`\t`、`\"` 等）

**重要**：添加新工具时，请考虑是否需要类似的解析逻辑来处理复杂内容。

### LLM 配置

- 模型：`gpt-4o-mini`
- `max_tokens=4096` - 对于生成较长内容（如完整 HTML 文件）很关键
- `temperature=0` - 确定性输出

### 提示词中的工具格式

系统提示词指导 LLM 对复杂内容使用三引号：
```
<action>write_file(filename, """包含 "引号" 和 '撇号' 的内容""")</action>
```

## 输出目录

生成的文件写入到 `./output/` 目录（如果不存在会自动创建）。
