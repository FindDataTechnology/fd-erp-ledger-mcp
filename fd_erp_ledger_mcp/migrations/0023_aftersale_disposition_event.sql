-- 售后处置审计事实（change: add-erp-aftersale-disposition）。
--
-- 处置（接单/处置中/完成/驳回）是**流程记录**，不是账务事实：数量变化由退货入库/
-- 换货出库经库存作业车道另行产生，本类型只留审计轨迹（谁在何时把申请推进到哪一步、
-- 驳回理由、绑定的库存单据）。因此 requires_posting=false。
--
-- 状态真源不在这里：申请状态由模板层追加的处置记录折叠得出（见
-- fd_erp_vertical_templates/orchestration.py#AfterSalesOrchestrator）。本类型是
-- 跨板块只读聚合与审计的出口；一致性闸按「处置记录条数 == 本类型事件条数」对账。
--
-- 幂等键：`aftersale:<申请单号>:<动作>`。

INSERT INTO event_types
    (event_type, description, payload_schema, finality_granularity,
     revision_window, requires_posting)
VALUES
    ('aftersale.disposition_recorded',
     '售后处置记录（接单/处置中/完成/驳回；审计事实，不落分录）',
     '{"required":["action","status","by","at"],
       "properties":["action","status","by","at","reason","inventory_ref"]}'::jsonb,
     'day', INTERVAL '0', false)
ON CONFLICT (event_type) DO NOTHING;
