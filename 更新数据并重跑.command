#!/bin/bash

# macOS 双击入口：更新数据、回测、稳健性分析、报告和自动测试。

set -u
PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$PROJECT_DIR" || exit 1

clear
echo "================================================"
echo "  更新市场数据并重新运行完整研究"
echo "================================================"
echo
echo "这个过程会依次完成："
echo "1. 下载 ETF 行情与宏观数据"
echo "2. 生成信号和宏观状态"
echo "3. 运行策略与基准回测"
echo "4. 运行稳健性检验"
echo "5. 更新中英文研究报告"
echo "6. 运行自动测试"
echo

if ! command -v python3 >/dev/null 2>&1; then
    echo "错误：没有找到 Python 3。"
    echo "请先安装 Python 3，再重新双击这个文件。"
    echo
    read -r -p "按回车键关闭窗口……"
    exit 1
fi

if ! python3 -c "import pandas, streamlit, yfinance" >/dev/null 2>&1; then
    echo "正在安装或补全项目依赖……"
    echo
    if ! python3 -m pip install -e .; then
        echo
        echo "依赖安装失败。请检查网络，然后重新双击这个文件。"
        read -r -p "按回车键关闭窗口……"
        exit 1
    fi
fi

echo "开始运行，请不要关闭这个窗口……"
echo

if ./reproduce.sh; then
    echo
    echo "================================================"
    echo "更新成功。"
    echo "现在可以双击“打开仪表盘.command”查看最新结果。"
    echo "中文报告：reports/研究报告_中文.md"
    echo "================================================"
else
    EXIT_CODE=$?
    echo
    echo "================================================"
    echo "运行没有完成（错误代码：$EXIT_CODE）。"
    echo "最常见原因是网络暂时无法连接 FRED 或 yfinance。"
    echo "请检查上方最后几行提示，稍后重新双击这个文件。"
    echo "================================================"
fi

echo
read -r -p "按回车键关闭窗口……"

