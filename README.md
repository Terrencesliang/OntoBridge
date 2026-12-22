# OntoBridge

用一套业务模型连接多个系统，让业务人员能用自然语言查询数据，沿关联图谱追溯到具体记录。

## 项目结构

```text
OntoBridge/
├── frontend/
│   ├── admin/        管理后台、建模向导、图谱画布
│   ├── chat/         登录、问答、交互式图谱
│   └── examples/     产品知识库与报销实验页面
├── backend/
│   ├── server.py     服务启动入口与管理 API
│   ├── reader.py     问答 API 与来源追溯
│   ├── fixtures/     虚构示例数据
│   └── requirements.txt
├── tests/            权限、同步与浏览器测试
└── start.cmd         Windows 一键启动
```

前端使用原生 HTML、CSS 和 JavaScript，由 Python 后端提供静态资源和 API，无需额外安装 Node.js。运行数据仍保存在仓库根目录，由 Git 忽略。

## 快速启动

建议在 Windows 和 Python 3.12 环境中运行。在仓库目录打开 PowerShell。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
.\.venv\Scripts\python.exe backend/server.py
```

打开 [业务问答](http://127.0.0.1:18747/)，首次创建的本机账号为管理员。通过头像菜单进入 [管理端](http://127.0.0.1:18746/studio)。两个页面使用相同的浏览器登录状态。

首次启动会在本地生成 21 类对象、28 条关系和 7,163 条模拟记录。可以先在知识图谱选择「生产与质检」，从生产工单追溯设备、销售订单和产品。工作台的建模向导支持导入 Excel、CSV 和预览关系匹配结果。

## AI 问答

在启动服务的进程环境中配置 DEEPSEEK_API_KEY 和 BOSS_AGENT_LLM_MODEL。使用你账号可访问的 DeepSeek 模型。没有配置密钥时可使用本地建模与图谱功能。

可尝试提问「销售订单按客户区域分组，销售金额合计是多少？」查询计划由模型生成，筛选、关联和汇总在本地执行。模型可接收问题、近期提问和表结构等元数据。请勿提交敏感内容。核对答案中的筛选条件与计算依据。

## 数据接入与安全

- 支持 SQLite、MySQL、PostgreSQL 和 SQL Server。SQL Server 需安装 ODBC Driver 18。使用只读账号，连接信息使用 Windows DPAPI 加密保存。
- 增量同步需要稳定的唯一主键和递增的更新字段。删除和历史回填需全量同步。单次导入请求上限为 10 MB。
- 只有管理员可以维护模型。发布对象后，登录用户可以查询其所有字段，发布前请脱敏。
- 这是本地实验平台，默认仅监听回环地址。不要直接部署到公网。请勿提交数据库、账号文件或凭据。

## 验证

在全新副本首次启动后可执行 python tests/test_roles.py 和 python tests/test_hub.py。浏览器检查脚本 tests/check_factory.py 与 tests/check_graph.py 另需 Playwright 和 Microsoft Edge，使用初始模拟数据。
