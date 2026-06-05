# 前端 API 基址修复 Spec

## Why

当前 `frontend/src/lib/api.ts` 直接读取 `NEXT_PUBLIC_API_BASE_URL` 作为请求基址，这会让浏览器端请求策略和 Next.js 的 `/api` rewrite 发生冲突。结果是前端在不同运行方式下可能绕过本地代理、命中错误地址，或者出现页面与接口链路不一致的问题。

## What Changes

- 调整前端 API 客户端的基址解析策略，区分浏览器端与服务端的调用场景
- 保证浏览器端默认优先使用相对路径 `/api/...`，复用 Next.js rewrite
- 仅在明确需要时使用显式环境变量作为绝对基址
- 统一 `api.ts` 中 URL 拼接逻辑，避免重复配置和环境歧义
- 补充针对 `api.ts` 的最小验证，覆盖常见运行模式

## Impact

- Affected specs: 前端 API 请求、Next.js 代理转发、Docker 部署下的前后端联通
- Affected code: `frontend/src/lib/api.ts`, `frontend/next.config.mjs`, 依赖 `api.ts` 的前端页面

## ADDED Requirements

### Requirement: 浏览器端 API 请求应优先走相对路径

系统 SHALL 在浏览器环境下默认通过相对路径访问后端接口，以便统一复用 Next.js 的 `/api/:path*` rewrite 能力。

#### Scenario: 浏览器端未配置公开 API 基址

- **WHEN** 前端页面在浏览器中调用 `api.ts` 发起请求
- **AND** 未显式启用公开绝对 API 基址
- **THEN** 请求地址应为相对路径，如 `/api/v1/health`
- **AND** 请求应通过 Next.js rewrite 转发到后端

#### Scenario: Docker 开发环境访问后端

- **WHEN** 用户通过 `http://localhost:3000` 访问前端页面
- **THEN** 浏览器端请求不应直接访问容器内 `backend:8000`
- **AND** 请求应继续通过前端应用自身的 `/api` 代理转发

### Requirement: 绝对基址只能在明确场景下生效

系统 SHALL 仅在明确需要的场景下使用环境变量中的绝对 API 基址，避免默认覆盖浏览器端的相对路径策略。

#### Scenario: 显式配置外部 API 域名

- **WHEN** 运行环境明确要求前端直接请求某个公开 API 域名
- **THEN** `api.ts` 才应使用显式配置的绝对基址
- **AND** 该行为应可预测，不与 rewrite 默认策略冲突

## MODIFIED Requirements

### Requirement: 前端 API 客户端基址解析

前端 API 客户端 SHALL 根据运行环境解析请求基址：

- 浏览器端默认使用相对路径
- 仅在显式配置且符合场景时使用绝对路径
- URL 拼接后不得出现重复前缀、空前缀歧义或错误跨域目标

#### Scenario: 当前 `api.ts` 调用任意业务接口

- **WHEN** 页面调用 `getCompanies`、`searchAI`、`addAISearchResultToCRM` 等封装方法
- **THEN** 这些方法应共享同一套基址解析规则
- **AND** 不得因单个页面或部署方式不同而出现不同的目标地址

## REMOVED Requirements

### Requirement: 浏览器端默认直接信任 `NEXT_PUBLIC_API_BASE_URL`

**Reason**: 该策略会让浏览器端绕过 Next.js 本地代理，并与现有 rewrite 配置冲突。

**Migration**: 浏览器端默认回归相对路径策略；如确需绝对地址，需通过新的显式条件启用，并验证与部署方式一致。
