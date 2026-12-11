# 第9题：调研与方案选择

核验日期：2026-12-11（北京时间）。题目 ppt-710fbc72，公开版本 ARMI:2611.000103v2。

## 实际阅读与比较

| 来源与阅读范围 | 可借鉴思想 | 局限与本题调整 |
| --- | --- | --- |
| [PPTAgent](https://arxiv.org/html/2501.03936v3)，§2.2–2.3、§3 | 先分析参考页的功能和槽位，再编辑生成；内容、设计、连贯性分别检查 | 不复现完整模型系统；用确定性的 OOXML 部件与占位符索引清点替代模板视觉猜测 |
| [DeepPresenter](https://arxiv.org/html/2602.22839v1)，§2.1–2.3 | 内容规划与制作分开落盘；渲染后观察溢出、缺图、低对比度 | 其自由 HTML 页面路线不能保证已有 PPTX 模板继承；只借鉴实际渲染驱动修订，不照搬自由重建 |
| [Paper2Slides](https://github.com/HKUDS/Paper2Slides)，README pipeline、checkpoint、configuration | 提取、分析、计划、生成分别保存，避免失败后全部重做 | 公开项目的图像生成/API依赖不适合900秒未知环境；本作品不用额外模型密钥，不把项目宣传当作实测 |
| [Microsoft PresentationML](https://learn.microsoft.com/en-us/office/open-xml/presentation/structure-of-a-presentationml-document)，parts与presentation结构；[slide layouts](https://learn.microsoft.com/en-us/office/open-xml/presentation/working-with-slide-layouts)，schema与继承 | presentation→slide→layout→master→theme 是实际关系；layout 应映射对应内容 | 原包保留目标 master/layout/theme，逐页追溯关系和哈希；原稿跨模板迁移时显式映射槽位，不按slideN文件名推断放映顺序 |
| [python-pptx 占位符说明](https://python-pptx.readthedocs.io/en/latest/user/placeholders-using.html)，idx、位置继承、picture插入 | idx不是列表位置，位置覆盖会中断继承；默认图像填充会裁切 | 本作品采用标准库 OOXML 操作而非此库；文本槽位尽量无局部位置/字号覆盖；科研图默认contain，裁切须有理由 |
| [Penn State assertion-evidence研究](https://www.writing.engr.psu.edu/research.html)，同讲稿不同页面结构的实验说明 | 一页一个有证据的主张，图表支持，条件进入备注 | 教育实验不能外推为本Skill增益；问题页、方法页、未确定结论允许主题标题，不强造因果 |
| [LibreOffice转换说明](https://help.libreoffice.org/latest/en-US/text/shared/guide/convertfilters.html)，命令、过滤器 | 从最终可编辑文件实际导出，记录过滤器与环境 | 独立临时profile、超时、检测真实新文件；PDF再逐页PNG，不能以文件存在宣称已在PowerPoint播放 |
| [PyMuPDF图像说明](https://pymupdf.readthedocs.io/en/latest/recipes-images.html)，dpi、clip、等比适配 | 原PDF页包含矢量轴、图例，裁剪整张图优于盲提内嵌图片 | 保留页码、bbox、dpi、来源哈希；裁图不冒充可编辑数据图，不反推未给出的数值 |

## 选定问题与整合

明确问题：把学术内容映射到真实目标模板，并给整册建立可复核的继承链、证据和渲染记录。

作品采用“输入与模板清点→来源账本→页级计划→原生OOXML编辑→真实导出→逐页科学与视觉复核”。核心工具只依赖Python标准库；真实渲染使用环境已有LibreOffice和Poppler，PDF裁剪可选PyMuPDF。避免依赖个人路径、专属模型服务或本地私有模板。

内容理解仍由加载Skill的Agent根据原始材料完成。脚本负责可靠的模板继承、原对象/关系复制、文本与图表定位、等比图片放置、原生表格、备注、哈希和结构检查；脚本不能证明科学内容正确。

## 验证边界

用明确标注的合成材料检验两种宽高比、长标题、非连续占位符索引、原稿迁移、原生可编辑图表/表格、重复生成、缺图/缺版式/字体缺失/导出失败。实际渲染每页并检查。对照是相同内容的直接排版候选与修正结果，仅能证明具体机械缺陷及修复；上游作品只作定性方法对照。没有运行官方隐藏案例或基础Agent，不编造增益和正式分数。

