# StyleMate 第 54 期本地选片样刊

在仓库根目录执行 `node frontend/scripts/issue53/build.mjs`，生成 `.local-run/StyleMate-54.html`。保留第 49 期原文件。

第 49 期的 160 张照片合入穿搭和单品两栏。另有 13 张独立摄影和 25 张外部图片引用。每张独立摄影的作者、来源和许可见 catalog.json 或 frontend/public/inspiration/credits.html，图片经缩放和 WebP 转码。图片各自的许可独立于代码。外部品牌与媒体照片在阅读对应章节时由浏览器向原站请求，未打包进文件，使用前请核对授权。仅供本地审核，不随生产站发布。


## 第 55 期人工审核

执行 `node frontend/scripts/issue53/build.mjs "../穿搭图片素材库"`，用含「穿搭」「单品」两个子目录的本地目录生成 .local-run/StyleMate-55.html。支持 JPG、PNG、WebP，按内容去重。可选的素材清单.csv 按分类、文件名匹配来源，沿用八列格式，不支持字段内含逗号。根目录的总览图会跳过。

在同一浏览器、同一路径打开，进度存放在 localStorage。卡片或大图都能保留、删除或撤销。最终确定跨两栏汇总，仅导出保留项的 JSON 清单，可以继续审核。清单不含图片，关联原文件相对路径或旧图 ID。审核页内嵌本地图，删除只修改审核状态，请勿公开分享审核页。
