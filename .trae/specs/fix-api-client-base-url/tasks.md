# Tasks

- [x] Task 1: 梳理 `api.ts` 当前基址解析逻辑，明确浏览器端与服务端的差异行为。
  - [x] SubTask 1.1: 识别 `NEXT_PUBLIC_API_BASE_URL` 与 `next.config.mjs` rewrite 的交互关系
  - [x] SubTask 1.2: 明确当前错误场景和期望请求路径

- [x] Task 2: 调整前端 API 客户端的基址解析策略，保证浏览器端默认走相对路径。
  - [x] SubTask 2.1: 收敛 `getBaseUrl` 或等价逻辑，区分浏览器端与非浏览器端
  - [x] SubTask 2.2: 保持现有业务 API 封装调用方式不变
  - [x] SubTask 2.3: 确保上传接口、查询参数和 JSON 请求都沿用修复后的统一 URL 逻辑

- [x] Task 3: 验证前端请求链路在当前项目中的行为正确。
  - [x] SubTask 3.1: 运行类型检查或诊断，确认 `api.ts` 修改后无新错误
  - [x] SubTask 3.2: 验证至少一个普通 JSON 请求和一个表单上传请求的目标地址策略正确
  - [x] SubTask 3.3: 验证 AI 搜索中心等依赖 `api.ts` 的页面不需要额外改动即可继续工作

# Task Dependencies

- Task 2 depends on Task 1
- Task 3 depends on Task 2
