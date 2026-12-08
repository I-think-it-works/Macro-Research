# -*- coding: utf-8 -*-
"""
一键更新脚本：执行 Notebook → 导出图表 → 推送到 GitHub（触发 Pages 自动部署）

用法：
    python update.py              # 正常更新
    python update.py --no-push    # 只执行 Notebook 和导出，不推送（本地调试用）

建议用 Windows 计划任务每天定时运行本脚本（配置方法见 README_使用说明.md）。
运行日志同时写入 update.log。
"""
import os
import subprocess
import sys
import logging
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
NOTEBOOK_DIR = ROOT / "notebooks"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(ROOT / "update.log", encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)
log = logging.getLogger("update")


def run(cmd, check=True, **kw):
    log.info("$ " + " ".join(str(c) for c in cmd))
    return subprocess.run(cmd, cwd=ROOT, check=check, **kw)


def main(push=True):
    notebooks = sorted(NOTEBOOK_DIR.glob("*.ipynb"))
    if not notebooks:
        log.error("notebooks/ 目录下没有找到 .ipynb 文件")
        return 1

    # 1. 逐个执行 Notebook（papermill 原地覆盖，Notebook 内的输出也会一并刷新）
    #    通过环境变量把网站目录的绝对路径传给 Notebook——papermill 执行时的工作目录
    #    是项目根目录而非 notebooks/，Notebook 里不能用 "../site" 这种相对路径定位网站目录。
    env = dict(os.environ, MACRO_SITE_DIR=str(ROOT / "site"))
    for nb in notebooks:
        log.info(f"[1/2] 执行 Notebook：{nb.name}")
        try:
            run([sys.executable, "-m", "papermill", str(nb), str(nb)], env=env)
        except subprocess.CalledProcessError:
            log.exception(f"Notebook 执行失败：{nb.name}（已跳过推送，请打开 Notebook 排查报错）")
            return 1

    if not push:
        log.info("--no-push 模式：跳过 git 推送，完成。")
        return 0

    # 2. 提交并推送（push 后 GitHub Actions 自动部署到 Pages）
    log.info("[2/2] 推送到 GitHub …")
    run(["git", "add", "-A"])
    r = run(["git", "commit", "-m", f"auto update {datetime.now():%Y-%m-%d %H:%M}"],
            check=False, capture_output=True, text=True)
    if r.returncode != 0:
        log.info("没有新内容需要提交（数据未变化）。")
    else:
        run(["git", "push"])
        log.info("已推送。GitHub Pages 通常 1–2 分钟后完成部署。")

    log.info("全部完成。")
    return 0


if __name__ == "__main__":
    sys.exit(main(push="--no-push" not in sys.argv))
