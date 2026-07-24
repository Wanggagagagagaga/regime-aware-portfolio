#!/bin/bash

# macOS 双击入口：直接打开项目 Dashboard。
# 这个窗口需要保持开启；关闭时按 Control+C。

set -u
PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$PROJECT_DIR" || exit 1

clear
echo "================================================"
echo "  宏观状态多资产配置研究系统"
echo "================================================"
echo

if ! command -v python3 >/dev/null 2>&1; then
    echo "错误：没有找到 Python 3。"
    echo "请先安装 Python 3，再重新双击这个文件。"
    echo
    read -r -p "按回车键关闭窗口……"
    exit 1
fi

if ! python3 -c "import streamlit" >/dev/null 2>&1; then
    echo "这是第一次运行，正在安装项目依赖……"
    echo
    if ! python3 -m pip install -e .; then
        echo
        echo "依赖安装失败。请检查网络，然后重新双击这个文件。"
        read -r -p "按回车键关闭窗口……"
        exit 1
    fi
fi

if [ ! -f "data/processed/nav_curves.parquet" ]; then
    echo "还没有找到回测结果。"
    echo "请先双击“更新数据并重跑.command”，完成后再回来。"
    echo
    read -r -p "按回车键关闭窗口……"
    exit 1
fi

echo "正在启动 Dashboard……"
echo "浏览器通常会自动打开。若没有，请访问 http://localhost:8501"
echo
echo "使用结束后，在这个窗口按 Control+C 关闭。"
echo "================================================"
echo

python3 -m streamlit run app/streamlit_app.py

echo
echo "Dashboard 已关闭。"
read -r -p "按回车键关闭窗口……"

