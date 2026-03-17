"""
ReAct 模式 Agent 示例
ReAct = Reasoning（推理） + Acting（行动）
让 LLM 在执行行动前进行推理，然后根据观察结果继续迭代
"""

import os
from dotenv import load_dotenv
from openai import OpenAI

# 加载 .env 文件
load_dotenv()

# 初始化 OpenAI 客户端，从环境变量读取 API_KEY 和 base_url
client = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY", "your-api-key"),
    base_url=os.getenv("OPENAI_BASE_URL")
)


class Tool:
    """工具基类"""

    def __init__(self, name: str, description: str):
        self.name = name
        self.description = description

    def call(self, *args, **kwargs):
        raise NotImplementedError


class FileReader(Tool):
    """文件读取工具"""

    def __init__(self, base_dir: str):
        super().__init__(
            name="read_file",
            description="读取文件内容。输入：文件名。输出：文件内容。"
        )
        self.base_dir = base_dir

    def call(self, filename: str) -> str:
        file_path = f"{self.base_dir}/{filename}"
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()
            return f"文件内容:\n{content}"
        except FileNotFoundError:
            return f"错误: 文件 '{file_path}' 不存在。"
        except Exception as e:
            return f"读取错误: {e}"


class FileWriter(Tool):
    """文件写入工具"""

    def __init__(self, base_dir: str):
        super().__init__(
            name="write_file",
            description="写入文件内容。输入：文件名和内容。对于包含引号、换行或复杂代码的长内容（如 HTML/JSON/JavaScript），请使用三引号 \\\"\\\"\\\" 包裹内容。输出：写入结果。"
        )
        self.base_dir = base_dir

    def call(self, filename: str, content: str = "") -> str:
        file_path = f"{self.base_dir}/{filename}"
        try:
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(content)
            return f"成功: 已将内容写入 '{file_path}'。"
        except Exception as e:
            return f"写入错误: {e}"


class ReActAgent:
    """ReAct 模式 Agent"""

    def __init__(self, tools: list[Tool], system_prompt: str = None):
        self.tools = {tool.name: tool for tool in tools}
        self.tool_descriptions = "\n".join([
            f"- {tool.name}: {tool.description}"
            for tool in tools
        ])

        # 工具调用格式说明
        format_guide = """

## 工具调用格式说明

- **write_file(filename, content)**：写入文件内容
- 对于包含引号、换行或复杂代码的长内容（如 HTML/JSON/JavaScript/Python 代码），请使用三引号 `\"\"\"` 包裹内容
- 示例：`<action>write_file(game.html, \"\"\"<html><body><h1>Hello</h1></body></html>\"\"\")</action>`
- 三引号可以包含任意字符（包括单引号、双引号、换行、转义字符等）
- 文件名不需要引号包裹
"""

        self.system_prompt = system_prompt or f"""你是一个 ReAct Agent，能够使用工具来解决复杂问题。

可用工具:
{self.tool_descriptions}
{format_guide}
请按照以下 XML 标签格式进行思考和行动:

<thought>思考当前情况，分析需要做什么</thought>
<action>工具名称(参数)</action>
<observation>工具返回的结果</observation>

当你获得最终答案时，使用:
<thought>总结思考</thought>
<answer>最终答案</answer>

重要提示:
1. 仔细思考每一步行动
2. 根据观察结果调整下一步行动
3. 不要编造工具返回的结果
4. 可以多次使用同一工具
5. 必须使用正确的 XML 标签格式
"""

    def run(self, query: str, max_iterations: int = 10) -> str:
        """运行 ReAct 循环"""
        messages = [
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": query}
        ]

        print(f"\n{'='*50}")
        print(f"用户问题: {query}")
        print(f"{'='*50}\n")

        for iteration in range(max_iterations):
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=messages,
                temperature=0,
                max_tokens=4096  # 增加输出长度限制
            )

            content = response.choices[0].message.content
            messages.append({"role": "assistant", "content": content})

            print(f"[迭代 {iteration + 1}]")
            print(f"{content}\n")

            # 解析并执行 Action（优先执行，即使后面有 answer）
            if "<action>" in content and "</action>" in content:
                action = self._parse_action(content)
                if action:
                    tool_name, tool_args = action
                    if tool_name in self.tools:
                        result = self.tools[tool_name].call(*tool_args)
                        observation = f"<observation>{result}</observation>"
                        messages.append({"role": "user", "content": observation})
                        print(f"{observation}\n")
                        # 如果有 answer 标签，也在同一轮处理
                        if "<answer>" in content and "</answer>" in content:
                            start = content.find("<answer>") + len("<answer>")
                            end = content.find("</answer>")
                            if end > start:
                                return content[start:end].strip()
                        continue  # 继续下一次迭代
                    else:
                        error = f"错误: 工具 '{tool_name}' 不存在"
                        messages.append({"role": "user", "content": error})
                        print(f"{error}\n")
                        continue

            # 检查是否给出了最终答案（没有 action 的情况）
            if "<answer>" in content and "</answer>" in content:
                start = content.find("<answer>") + len("<answer>")
                end = content.find("</answer>")
                if end > start:
                    return content[start:end].strip()
            if "<action>" in content:
                print(f"[DEBUG] 发现 action 标签，开始解析...")
                action = self._parse_action(content)
                print(f"[DEBUG] 解析结果: {action}")
                if action:
                    tool_name, tool_args = action
                    print(f"[DEBUG] 工具名: {tool_name}, 参数数量: {len(tool_args)}")
                    print(f"[DEBUG] 参数内容预览: {[str(a)[:50] for a in tool_args]}")
                    if tool_name in self.tools:
                        result = self.tools[tool_name].call(*tool_args)
                        observation = f"<observation>{result}</observation>"
                        messages.append({"role": "user", "content": observation})
                        print(f"{observation}\n")
                    else:
                        error = f"错误: 工具 '{tool_name}' 不存在"
                        messages.append({"role": "user", "content": error})
                        print(f"{error}\n")

        return "达到最大迭代次数，未能解决问题。"

    def _parse_action(self, content: str) -> tuple[str, list] | None:
        """解析 XML 格式的 Action 标签"""
        import ast

        if "<action>" in content and "</action>" in content:
            start = content.find("<action>") + len("<action>")
            end = content.find("</action>")
            action_str = content[start:end].strip()
            print(f"[DEBUG] action_str 长度: {len(action_str)}")
            print(f"[DEBUG] action_str 后200字符: {action_str[-200:]}")
            print(f"[DEBUG] action_str 是否以 ') ' 结尾: {action_str.endswith(')')}")

            # 解析 tool_name(arg1, arg2, ...)
            if "(" in action_str and action_str.endswith(")"):
                # 使用 rpartition 从最后一个括号分割，避免内容中的括号干扰
                tool_name, _, args_str = action_str.rpartition("(")
                tool_name = tool_name.strip()
                args_str = args_str[:-1].strip()  # 去掉最后的 ')'

                # 针对 write_file 特殊处理：只需要 2 个参数
                # 第一个参数是文件名（在第一个逗号之前）
                # 第二个参数是内容（第一个逗号之后的所有内容）
                if tool_name == "write_file":
                    print(f"[DEBUG] args_str 长度: {len(args_str)}")
                    print(f"[DEBUG] args_str 前200字符: {args_str[:200]}")
                    print(f"[DEBUG] args_str 后200字符: {args_str[-200:]}")
                    print(f"[DEBUG] args_str 最后一个字符: {repr(args_str[-1])}")
                    # 找到第一个不在引号内的逗号
                    first_comma = self._find_first_comma_outside_quotes(args_str)
                    print(f"[DEBUG] first_comma 位置: {first_comma}")
                    if first_comma != -1:
                        filename = args_str[:first_comma].strip().strip('"\'')
                        content_str = args_str[first_comma + 1:].strip()
                        print(f"[DEBUG] content_str 长度: {len(content_str)}, 前100字符: {content_str[:100]}")
                        print(f"[DEBUG] content_str 后100字符: {content_str[-100:]}")
                        print(f"[DEBUG] content_str 最后一个字符: {repr(content_str[-1])}")
                        print(f"[DEBUG] 以 '''\"\"\"' 开头: {content_str.startswith('\"\"\"')}")
                        print(f"[DEBUG] 以 '''\"\"\"' 结尾: {content_str.endswith('\"\"\"')}")

                        # 智能解析内容：检查开头引号类型并找到匹配的结尾
                        if not content_str:
                            return tool_name, [filename, ""]

                        # 检查三引号 - 从末尾向前查找，避免中间的三引号干扰
                        if content_str.startswith('"""'):
                            # 从末尾向前查找结尾三引号
                            if content_str.endswith('"""') and len(content_str) >= 6:
                                # 去掉首尾各3个引号
                                content_str = content_str[3:-3]
                            else:
                                # 找不到配对，直接去掉开头三引号
                                content_str = content_str[3:]
                        elif content_str.startswith("'''"):
                            if content_str.endswith("'''") and len(content_str) >= 6:
                                content_str = content_str[3:-3]
                            else:
                                content_str = content_str[3:]
                        # 检查普通引号
                        elif content_str.startswith('"'):
                            if content_str.endswith('"') and len(content_str) >= 2:
                                content_str = content_str[1:-1]
                            else:
                                content_str = content_str[1:]
                        elif content_str.startswith("'"):
                            if content_str.endswith("'") and len(content_str) >= 2:
                                content_str = content_str[1:-1]
                            else:
                                content_str = content_str[1:]
                        else:
                            # 没有引号包裹，直接使用
                            pass

                        # 处理转义字符（但保留 UTF-8 字符）
                        content_str = content_str.replace('\\n', '\n').replace('\\t', '\t').replace('\\"', '"').replace("\\'", "'").replace('\\\\', '\\')
                        return tool_name, [filename, content_str]

                # 使用 _parse_args 解析参数
                args = self._parse_args(args_str)
                return tool_name, args
            else:
                # 无参数的工具调用
                return action_str, []
        return None

    def _find_matching_quote_end(self, s: str, start: int) -> int:
        """从 start 位置开始，找到匹配的结尾引号位置

        Args:
            s: 字符串
            start: 开始位置（应该是开引号的位置）

        Returns:
            匹配的结尾引号位置，未找到返回 -1
        """
        if start >= len(s):
            return -1
        quote_char = s[start]
        if quote_char not in ('"', "'"):
            return -1

        # 检查是否是三引号
        is_triple = False
        if start + 2 < len(s) and s[start:start+3] == quote_char * 3:
            is_triple = True
            i = start + 3
        else:
            i = start + 1

        while i < len(s):
            if is_triple:
                # 三引号结束：查找连续三个相同引号
                if i + 2 < len(s) and s[i:i+3] == quote_char * 3:
                    return i + 2
            else:
                # 单引号结束
                if s[i] == quote_char and (i == 0 or s[i-1] != '\\'):
                    return i
            i += 1
        return -1

    def _find_first_comma_outside_quotes(self, s: str) -> int:
        """找到第一个不在引号内的逗号位置"""
        in_quotes = False
        quote_char = None
        is_triple = False
        i = 0
        while i < len(s):
            c = s[i]
            if c in ('"', "'"):
                # 检查是否是转义的引号
                if i > 0 and s[i-1] == '\\':
                    i += 1
                    continue
                if not in_quotes:
                    in_quotes = True
                    quote_char = c
                    # 检查是否是三引号开始
                    if i + 2 < len(s) and s[i:i+3] == c * 3:
                        is_triple = True
                        i += 2
                elif c == quote_char:
                    if is_triple:
                        # 三引号结束需要连续三个
                        if i + 2 < len(s) and s[i:i+3] == c * 3:
                            in_quotes = False
                            quote_char = None
                            is_triple = False
                            i += 2
                    else:
                        in_quotes = False
                        quote_char = None
            elif c == ',' and not in_quotes:
                return i
            i += 1
        return -1

    def _parse_args(self, args_str: str) -> list:
        """解析参数字符串，正确处理引号和逗号"""
        import ast
        import re

        if not args_str:
            return []

        try:
            # 尝试使用 ast.literal_eval 解析
            parsed = ast.literal_eval(f"({args_str},)")
            if isinstance(parsed, tuple):
                args = list(parsed)[:-1] if len(parsed) > 1 else list(parsed)
                return args
        except (ValueError, SyntaxError):
            pass

        # 备用方案：使用正则表达式匹配引号内的内容
        # 匹配模式：单引号或双引号包裹的字符串
        pattern = r'(["\'])((?:(?!\1).|\\\\.)*)\1'
        matches = re.findall(pattern, args_str)
        args = [m[1] for m in matches]

        # 如果没有匹配到引号包裹的内容，尝试按逗号分割
        if not args:
            # 按逗号分割，但要处理引号
            parts = []
            current = ""
            in_quotes = False
            quote_char = None
            for char in args_str:
                if char in ('"', "'") and (not current.endswith('\\') or current.count('\\') % 2 == 0):
                    if not in_quotes:
                        in_quotes = True
                        quote_char = char
                    elif char == quote_char:
                        in_quotes = False
                        quote_char = None
                    current += char
                elif char == ',' and not in_quotes:
                    parts.append(current.strip())
                    current = ""
                else:
                    current += char
            if current.strip():
                parts.append(current.strip())
            args = [p.strip().strip('"\'') for p in parts if p.strip()]

        return args


# ============ 使用示例 ============

def main(base_dir: str = "./workspace"):
    """运行 Agent

    Args:
        base_dir: 文件读写工具的基础目录，默认为 ./workspace
    """
    # 创建工作目录（如果不存在）
    import os
    os.makedirs(base_dir, exist_ok=True)

    # 创建工具集
    tools = [
        FileReader(base_dir),
        FileWriter(base_dir),
    ]

    # 创建 Agent
    agent = ReActAgent(tools)

    # 测试问题
    questions = [
        f"将 '你好，世界！' 写入文件 hello.txt",
        "读取文件 hello.txt 的内容",
    ]

    for question in questions:
        answer = agent.run(question)
        print(f"\n{'='*50}")
        print(f"最终答案: {answer}")
        print(f"{'='*50}\n")


if __name__ == "__main__":
    main()
