# 方向二（可选）：基于比赛统一镜像构建，必须写明 digest
# 开赛后把下面两行替换成官方镜像 + digest（从赛事通知/群里拿）
ARG BASE_IMAGE=lmsysorg/sglang:latest
FROM ${BASE_IMAGE} AS base
# ↑ 正式提交必须写成：FROM lmsysorg/sglang:<tag>@sha256:<digest>

WORKDIR /app
COPY app ./app
COPY data ./data
COPY bench ./bench
COPY scripts ./scripts

# 离线：所有依赖必须已在基础镜像里；这里不 pip install
ENV PYTHONUNBUFFERED=1
EXPOSE 30000

# 默认入口：一键起服务 + 跑批处理（审单）
CMD ["bash", "deploy/start.sh"]
