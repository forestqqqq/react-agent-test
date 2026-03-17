"""
运行 ReAct Agent 创建贪吃蛇游戏
"""

import os
from agent import ReActAgent, FileReader, FileWriter


def main():
    # 设置输出目录
    output_dir = "./output"
    os.makedirs(output_dir, exist_ok=True)

    # 创建工具集
    tools = [
        FileReader(output_dir),
        FileWriter(output_dir),
    ]

    # 创建 Agent
    agent = ReActAgent(tools)

    # 让 Agent 创建贪吃蛇游戏
    question = """
请帮我创建一个网页版的贪吃蛇游戏，要求：
1. 使用 HTML + CSS + JavaScript 实现
2. 游戏画布大小为 400x400 像素
3. 贪吃蛇用绿色显示，食物用红色显示
4. 使用方向键控制蛇的移动
5. 显示当前分数
6. 游戏结束后可以重新开始

请将完整的游戏代码一次性写入文件 snake_game.html（所有代码在一个文件中，包括内嵌的 CSS 和 JavaScript）
"""

    answer = agent.run(question, max_iterations=15)
    print(f"\n{'='*50}")
    print(f"最终答案: {answer}")
    print(f"{'='*50}\n")


if __name__ == "__main__":
    main()
