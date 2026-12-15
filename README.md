# StyleMate Web

StyleMate 是一个以个人数字衣橱为基础的 Web 穿搭助手。

项目将逐步实现衣物管理、搭配组合、社区分享，以及调用现有 AI API 完成衣物识别和搭配建议。

## 当前阶段

- `v0.1.0`：初始化 Web 项目工程
- `feat/auth-wardrobe`：用户表迁移与可审核的前端页面 Demo（开发中）

## 本地启动

Windows 上可以在 `web` 文件夹双击 `start-local.cmd`：脚本会检查已安装的依赖、更新本地数据库、启动前后端，并打开浏览器。结束测试时双击 `stop-local.cmd`。重复双击启动不会重复开服务。运行记录和日志保存在被 Git 忽略的 `.local-run/`，脚本只停止它自己启动的进程。首次使用仍需先安装下述前后端依赖。

先在 `backend` 文件夹安装 `requirements-dev.txt`、执行 `python -m alembic -c alembic.ini upgrade head`，再运行 `python -m uvicorn app.main:app --reload`。后端默认使用 `backend/stylemate.db`；生产环境需在仓库根目录的 `.env` 设置至少 32 字符的 `AUTH_SECRET_KEY`。

另开终端，在 `frontend` 文件夹运行 `npm install`（首次）和 `npm run dev`，打开终端显示的本地地址。开发服务器会把 `/api` 请求转发给本机 8000 端口的后端。

网页右上角可注册、登录；“我的资料”可以修改账号昵称、上传或移除头像，以及退出登录。头像保存在后端，显示在顶部和社区作者旁；支持 1 MB 以内的 PNG、JPEG、WebP 或 GIF。用户名为 3–30 位字母、数字或下划线，密码至少 8 位。游客可浏览社区，发布穿搭需要登录。

Demo 可录入单件衣物或整套穿搭（整套照片或至少两件衣橱单品），用颜色、品类、季节关键词搜索搭配。穿搭广场可检索社区穿搭、我的穿搭、我的发布和我的收藏。点作者头像可查看其公开穿搭，登录后可以点赞、收藏。在衣橱或“我的穿搭”中点图直接编辑。用“穿搭对比”预览未保存的修改，点“返回编辑”继续。编辑自己的社区帖子请点“编辑社区发布”。我的发布还支持撤回、重新发布和永久删除。旧帖可点“保存到我的穿搭”找回私人副本。社区、收藏、作者主页和我的发布点图可查看详情，点标签可搜索同类穿搭。从详情进入对比后，返回可继续浏览原帖。智能搭配结果直接进入对比。

广场支持用空格组合关键词，按风格、季节、颜色、品类筛选，按最新发布或最多点赞排序。每次加载 20 条公开穿搭，滚动到底继续加载。游客在公开内容之后还能查看本地示例。

登录后，衣橱和穿搭随账号保存。在连接同一后端的设备上重新登录或刷新页面即可加载。私人图片保存在数据库中，每张限 1 MB。穿搭记录保留保存时的单品快照。仅当关联的帖子仍公开时，保存私人穿搭会询问是否同步更新原帖，点赞和收藏会保留。未发布或已撤回时直接保存私人版本，撤回的帖子保持原样。编辑社区帖子不会反向修改私人记录。商品图入口需要手动选择标签；云端部署和 AI 尚未接入。

游客演示含 33 件四季衣物和 13 套示例穿搭。游客数据只保存在浏览器。新账号从空衣橱开始。旧用户请在原浏览器、原网址登录，核对账号后点“导入到我的账号”。导入会跳过未改动的示例衣物，在同一账号内按旧编号去重，保留浏览器原件。衣橱、搭配选择和录入整套穿搭时的衣物列表可按品类展开或收起。搭配推荐可同时选择多件衣物，结果必须包含全部选中单品；季节或基础品类冲突会提示调整。对比页右侧既可按来源、季节、衣物品类和关键词筛选已有整套，也可从当前衣橱即时自定义一套进行实时对比；临时组合不会自动保存。

“智能搭配”还会从当前衣橱挑选真实单品，按季节、完整穿搭结构和类别搭配统计生成候选。类别统计由 [Polyvore Dataset](https://github.com/xthan/polyvore-dataset) 的训练集整理而来，参考 Han 等人 2017 年的 *Learning Fashion Compatibility with Bidirectional LSTMs*。这里仅保存 [轻量统计](frontend/src/data/compatibility.json) 和 [转换脚本](backend/scripts/build_outfit_priors.py)；原始数据、图片不上传，也不作为网站运行时依赖。类别共同出现的频率只用于排序，不代表审美判断或 AI 识图。

如需重新生成统计：从上述数据集下载 `polyvore.tar.gz` 和 `category_id.txt` 到 `backend/data/raw/`，在仓库根目录运行 `python backend/scripts/build_outfit_priors.py backend/data/raw/polyvore.tar.gz backend/data/raw/category_id.txt frontend/src/data/compatibility.json`。

验证：在 `backend` 文件夹运行 `python -m unittest discover -s tests -v`；在 `frontend` 文件夹运行 `npm test` 和 `npm run build`。

