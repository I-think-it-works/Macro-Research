# 宏观图表个人网站 · 使用说明

## 这是什么

一套"Notebook 定时执行 → 图表自动导出 → 静态网站自动更新"的完整骨架：

```javascript
Windows 计划任务（每天定时）
  → update.py
      → papermill 执行 notebooks/China Macro.ipynb（拉最新数据、重画所有图）
      → Notebook 末尾的导出单元格把所有图存为 site/charts/*.png + site/manifest.json
      → git push
  → GitHub Actions 自动把 site/ 部署到 GitHub Pages
  → 网站更新完成
```

网站本身只是读取 `manifest.json` 和图片的纯静态页面，不需要服务器、不需要数据库。

## 目录结构

```javascript
macro-site/
├── notebooks/
│   └── China Macro.ipynb        # 你的 Notebook（已在末尾追加"网站导出"单元格）
├── site/                        # 网站根目录（GitHub Pages 发布的就是这个文件夹）
│   ├── index.html               # 看板页面（分组导航 + 图表卡片 + 点击放大）
│   ├── manifest.json            # 图表清单（由 Notebook 自动生成，勿手改）
│   └── charts/                  # 导出的 PNG（由 Notebook 自动生成）
├── update.py                    # 一键更新脚本
└── .github/workflows/deploy.yml # GitHub Pages 自动部署配置
```

## 首次设置（约 15 分钟）

### 1. 安装依赖

```bash
pip install papermill
```

Notebook 本身用到的 akshare、yfinance 等你环境已有，不用重装。

### 2. 本地先跑通

```bash
cd macro-site
python update.py --no-push
```

跑完后检查：

- `site/charts/` 下应生成 28 张 PNG（数量 = Notebook 中图形的创建数量）；
- `site/manifest.json` 已生成；
- 在 `site/` 目录运行 `python -m http.server`，浏览器打开 `http://localhost:8000` 预览网站
（直接双击 index.html 会因浏览器安全限制加载不了清单，必须用 http 方式预览）。

### 3. 推上 GitHub

```bash
git init
git add -A
git commit -m "init"
git remote add origin https://github.com/你的用户名/你的仓库.git
git branch -M main
git push -u origin main
```

### 4. 开启 GitHub Pages

仓库页面 → **Settings → Pages → Source 选 "GitHub Actions"**。
之后每次 push，`Actions` 标签页里会自动跑部署，1–2 分钟后网站生效，网址形如：
`https://你的用户名.github.io/你的仓库/`

### 5. 配置 Windows 定时任务

任务计划程序 → 创建任务：

- **常规**：名称随意，勾选"不管用户是否登录都要运行"（可选）；
- **触发器**：每天，比如早上 8:00（宏观数据多在上午发布）；
- **操作**：启动程序
- 程序：`C:\...\python.exe`（你装 papermill 的那个 Python）
- 参数：`C:\...\macro-site\update.py`
- 起始于：`C:\...\macro-site`
- **条件**：注意笔记本默认"只有在使用交流电源时才启动"，接电源使用即可。

跑一次任务后看 `update.log` 确认成功。

## 日常维护

### 新增一张图

1. 在 Notebook 里正常写数据 + 画图代码（什么都不用改）；
2. 打开末尾的"网站导出"单元格，在 `CHART_MANIFEST` 里**按图形创建顺序**插入一行：

```python
   {"id": "new_chart", "group": "货币与信贷", "title": "新图表标题", "desc": "可选的卡片说明"},
```

3. 运行 `python update.py`，网站自动多一个卡片。

### 改图表标题 / 分组 / 说明

只改 `CHART_MANIFEST` 里对应行的文字，重跑 update.py 即可。
`group` 相同的图会归入网站同一个板块，导航栏自动更新。

### 改网站外观

所有样式都在 `site/index.html` 顶部 `<style>` 里，配色改 `:root` 中的变量即可。

## 几个关键机制（出问题先看这里）

1. **Notebook 为什么能一次性导出所有图？**
Setup 单元格里加了 `InlineBackend.instance().close_figures = False`。
Jupyter 默认每个单元格渲染完就关闭图形，这个设置让 28 张图全部存活到 Notebook 末尾，
由导出单元格统一编号导出。**不要删它**，也不要在中间单元格调用 `plt.close()`。
（注意：必须用 InlineBackend 这种写法。新版 matplotlib 中 `rcParams['inline.close_figures']`
在后端激活前并不存在，直接设置会报 `KeyError: 'inline.close_figures' is not a valid value`。）
2. **清单和图是按"创建顺序"对应的，不是按单元格顺序。**
如果某个单元格画了两张图、或临时调试多画了一张，清单就会错位。
导出单元格会打印每张图的编号，数量对不上时按提示核对 `CHART_MANIFEST`。
3. **数据拉取失败 = 当天不更新。**
update.py 在 Notebook 报错时会中止且不推送，网站保持上一版，日志里能看到原因。
akshare 接口偶尔抽风，第二天定时任务会自动恢复。
4. **GitHub Pages 国内访问偏慢。**
自用足够；如果在意速度，可以把同一个仓库再挂到 Cloudflare Pages
（构建输出目录填 `site`，无需构建命令），国内访问明显更快，产物完全不用改。
5. **想换成可交互图表（Plotly）？**
当前方案导出 matplotlib PNG，零侵入你的现有代码。
如果以后想要鼠标悬浮看数值的效果，可以把个别图的 `fig` 换成 Plotly 对象，
导出单元格改为 `fig.write_html(...)`，并在 manifest 的 `file` 写 `.html` 路径——
index.html 需要相应把卡片改成 iframe。需要时再说，我可以帮你改。