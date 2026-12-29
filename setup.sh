#!/bin/bash
# 下載重量版 KataGo（只要做一次）。用法：bash setup.sh
set -e
mkdir -p kg && cd kg
if [ ! -x katago ] || [ ! -s model.bin.gz ]; then
  curl -sSL --retry 3 -o kg.zip https://github.com/lightvector/KataGo/releases/download/v1.16.0/katago-v1.16.0-eigenavx2-linux-x64.zip
  curl -sSL --retry 3 -o model.bin.gz https://github.com/lightvector/KataGo/releases/download/v1.12.2/b18c384nbt-uec.bin.gz
  echo "c5fe4ed5de37961dab70fa27a7cea76f96e34de559ba8f52cdca0255cb3a5218  kg.zip" | sha256sum -c -
  echo "dd6a372c5496267347bd7c977b617f730f4d9198a2a075cc3d1a1047b4da5c4c  model.bin.gz" | sha256sum -c -
  unzip -oq kg.zip katago && chmod +x katago && rm kg.zip
fi
echo "KataGo 準備好了"
