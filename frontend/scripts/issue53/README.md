# StyleMate 第 54 期本地选片样刊

在仓库根目录执行 `node frontend/scripts/issue53/build.mjs`，生成 `.local-run/StyleMate-54.html`。保留第 49 期原文件。

第 49 期的 160 张照片合入穿搭和单品两栏。另有 13 张独立摄影和 25 张外部图片引用。每张独立摄影的作者、来源和许可见 catalog.json 或 frontend/public/inspiration/credits.html，图片经缩放和 WebP 转码。图片各自的许可独立于代码。外部品牌与媒体照片在阅读对应章节时由浏览器向原站请求，未打包进文件，使用前请核对授权。仅供本地审核，不随生产站发布。


## 第 55 期人工审核

执行 `node frontend/scripts/issue53/build.mjs "../穿搭图片素材库"`，用含「穿搭」「单品」两个子目录的本地目录生成 .local-run/StyleMate-55.html。支持 JPG、PNG、WebP，按内容去重。可选的素材清单.csv 按分类、文件名匹配来源，沿用八列格式，不支持字段内含逗号。根目录的总览图会跳过。

在同一浏览器、同一路径打开，进度存放在 localStorage。默认全部入选。卡片或大图点击删除，切换到已删除可恢复。最终确定跨两栏汇总，仅导出保留项的 JSON 清单，可以继续审核。清单不含图片，关联原文件相对路径或旧图 ID。审核页内嵌本地图，删除只修改审核状态，请勿公开分享审核页。

## 第 56 期追加审核

在仓库根目录执行 `node frontend/scripts/issue53/build.mjs "../穿搭图片素材库" "上轮定稿.json"`。生成 .local-run/StyleMate-56.html，沿用上一轮保留项，默认入选，只追加「一整套套装」下的子目录图片。旧外链可用 .local-run/selected/编号.jpg 本地副本。默认仅展示新增项，最终确定时合并两轮未删除的图片。请在同一浏览器和路径继续操作。

网站可选读入 frontend/src/approved.json（Selection 数组），图片在 frontend/public/approved/。这两处本地内容不进入 Git 或 Docker。未配置时使用原有六套照片，访客单品和私人衣橱保持独立。

## 第 58 期完整画册

为本地 approved.json 每条记录添加 chapter 分组名并按阅读顺序排列。从仓库根目录运行 `node frontend/scripts/issue53/lookbook.mjs`，在前端构建前生成 public/approved/index.html，并输出可离线查看的 .local-run/StyleMate-58.html。两份文件均只在本地使用。

## 第 59 期第三批审核

在仓库根目录执行 `node frontend/scripts/issue53/build.mjs "../穿搭图片素材库" "StyleMate-56-定稿.json" "第三批_男装夏装职场运动平铺"`，定稿路径按实际位置替换。读取新目录自己的八列素材清单，跳过未列出的总览和重复文件，沿用上次定稿。打开 .local-run/StyleMate-59.html，按目录筛选，最终确定导出所有未删除的图片记录。筛选仅影响浏览。

第 60 期使用 `node frontend/scripts/issue53/lookbook.mjs 60` 生成独立的 StyleMate-60.html。画册按 approved.json 的分组顺序展示，保留第 58 期离线文件。
