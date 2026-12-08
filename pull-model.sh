#!/usr/bin/env bash
# ============================================================
# Ollama 模型预拉取
# 用法：
#   ./pull-model.sh                  # 拉 .env 里配置的 OLLAMA_MODEL（默认 qwen:1.8b）
#   ./pull-model.sh qwen2.5:7b        # 拉指定模型
#
# 前提：ollama 服务已经起来了（docker compose up -d ollama）
# ============================================================

set -e
cd "$(dirname "$0")"

if [ ! -f .env ]; then
    echo "⚠️  没找到 .env，用默认 qwen:1.8b"
fi

# 从 .env 里读 OLLAMA_MODEL，没读到就用 qwen:1.8b
if [ -f .env ]; then
    MODEL=$(grep -E "^OLLAMA_MODEL=" .env | cut -d= -f2 | tr -d '[:space:]')
fi
MODEL="${1:-${MODEL:-qwen:1.8b}}"

echo "📦 预拉取模型：$MODEL"
docker compose exec -T ollama ollama pull "$MODEL"
echo "✅ 模型 $MODEL 拉取完成"
echo "   本地模型保存在 ollama_models 数据卷里，容器重建不会丢失"
