-- 酒店预订事件（change: hotel-vertical-end-to-end 任务组 1）。
--
-- 一笔预订落入事件账内核，成为 ERP 对账 / 交易面 / 营销转化三面**共享的单一事实**：
-- 三面各自按 `stable_id`（= 渠道预订号）引用同一条事件，MUST NOT 各存一份订单状态
-- （spec erp-vertical-hotel-chain「预订流经统一交易事件并按渠道归属」、
--  vertical-commerce-surface「垂直订单事件与面共享单一事实」）。
--
-- 与 `retail_payment_received`（到账事实）不是一件事：预订是「订单成立」这个业务事实，
-- 金额/币种/房夜/渠道/状态都在载荷里，夜审再据此出对账与核对建议——过账由夜审核对
-- 条目经确认门产生（recon/propose_correction_lines），故本类型 requires_posting=false，
-- 以免一登记就逼出分录（会导致「预订即收入」的错误口径）。
--
-- 幂等键：`stable_id` = `booking:<渠道>:<酒店>:<渠道预订号>`（预订源适配器生成）。
-- 板块归属 producer='erp'（类型注册表单一事实，调用方不得声明）。

INSERT INTO event_types
    (event_type, description, payload_schema, finality_granularity,
     revision_window, requires_posting)
VALUES
    ('hotel.booking_recorded',
     '酒店预订成立（ERP/交易/营销三面共享的单一订单事实；不落分录，夜审据此对账）',
     '{"required":["order_ref","hotel_id","channel","amount","currency","room_nights","checkin","checkout","status","at"],
       "properties":["order_ref","hotel_id","channel","amount","currency","room_nights","checkin","checkout","status","at","ancillary_revenue","guest_ref","source_ref"]}'::jsonb,
     'day', INTERVAL '0', false)
ON CONFLICT (event_type) DO NOTHING;
