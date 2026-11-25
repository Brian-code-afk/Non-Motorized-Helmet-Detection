# api/ 接手规则（成员 D）

只覆盖模型应用展示接口与 Vue3 演示界面；`data/`、`training/`、`inference/`、`docs/` 由其他成员维护，改动请走 PR 协商。

## 怎么改才安全：约束 → 为什么 → 怎么验证

1. **静态挂载写在业务路由与 SPA 回退之前。** 顺序错了不会报错，只会让 `/static/assets/*` 被回退成入口 HTML——页面能开、样式全丢。
   验证：`check_mount_order.py api --mode spa`。
2. **展示口径只放在纯函数里。** 后端 `domain.py`、前端 `src/lib/domain.js` 都只做判定与格式化，视图层不写阈值判断；服务端与前端的文案常量必须两处同改。
   验证：`api/tests/test_domain.py` 与 `npm run verify:contract`。
3. **响应字段显式声明。** 新增字段要同时写进装配处和 Pydantic 响应模型，否则会被静默丢弃，前端拿到 undefined。
   验证：后端导入 + `/api/model/info` 实测；前端构建。
4. **旧接口不改字段。** `/detect` 是已有调用方的契约；新能力走 `/api/detect`，两条路径共用 `_predict()`。
   验证：`tests/test_api.py` 全绿。
5. **端口读 `PORT`，路径从 `__file__` 推导。** 写死会本地能跑、换机器/云端起不来，且构建期不报错。
   验证：`check_portability.py` 扫源码（构建产物 `static/` 不是源码，需排除）。
6. **组件走收敛层、样式走令牌。** 业务组件不直接写第三方组件标签，样式不硬编码颜色/字号/圆角。
   验证：`npm run verify:tokens`、`npm run verify:components`。

## 启动

```bash
# 后端（单端口托管 API 与前端产物）
python -m uvicorn api.main:app --host 0.0.0.0 --port 8000

# 前端开发态（独立端口，/api 与 /health 代理到后端）
cd api/frontend && npm install && npm run dev
# 前端出产物到 api/static/
cd api/frontend && npm run verify
```

权重路径可用 `HELMET_WEIGHTS` 覆盖。推理依赖 `ultralytics` 在首次检测时懒加载，未安装时页面与元数据接口仍可用。

## 上传与并发约定

- **单张图片上限 10MB**：前端（`contract.js` 的 `MAX_UPLOAD_BYTES`）与后端（`domain.py` 的同名常量 + `validate_upload_size()`）共用同一契约，`verify:contract` 会锁住两边一致。超限、空文件、无法解码的图片统一返回 400。超过 5 类常量一并校验，当前共 12 项。
- **推理不占事件循环**：`detect_api` / `detect_legacy` 用 `asyncio.to_thread` 把同步的 `_predict()` 放进线程池。推理期间 `/health`、`/api/model/info` 等轻量端点仍可响应（实测 8.6 秒推理期间 `/health` 采样 199 次、平均 38ms）。
- **耗时口径**：`latency_ms` 只统计 `model.predict()`，**不含首次模型加载**（约 9 秒）。页面结果卡已标注这一点；"首次检测很慢、后续很快"属正常现象，不是故障。

## 闸门命令

```bash
SKILL=~/.workbuddy/skills/general-fast-vue/scripts
python $SKILL/check_mount_order.py   api --mode spa
python $SKILL/check_ratio_columns.py api
python $SKILL/check_append_only.py   api
python $SKILL/check_no_bare_print.py api
python $SKILL/check_portability.py   api/main.py   # 源码逐个扫，排除 static/ 构建产物
cd api/frontend && npm run verify
```

健康端点 `/health` 不读模型文件、不触发加载，可独立用于探活。
