"""cluster18: business/travel/transaction identifier + document/history
labels three mirrors - order/invoice/tracking/policy/claim/reference/
confirmation/reservation/transaction/parcel/waybill/container/plate/phone/
mobile/telephone/case/ticket/seat/flight/room/batch/lot/contract/receipt/
voucher/coupon/visa/mileage number, transaction/payment/invoice/order/
shipment/tracking/passport id, booking reference, frequent flyer, pnr,
air waybill, vin, license plate, ip/email/home/mailing/billing/shipping
address, gps coordinates, date of birth, birth date, maiden name, salary,
account balance, credit score, gift card balance, loyalty/reward points,
green card, work/residence permit, property deed, land title, vehicle
registration, insurance policy, bank statement, tax return, pay stub,
payslip, medical history, diagnosis, prescription, blood type, genetic
data, dna profile, location/browsing/search/chat/call/message history
+ CN 订单号族/运单族/交易流水族/出生日期/工资收入/余额信用/定位/车牌/
签证许可/出生结婚死亡房产土地证/保险单/银行流水/病史诊断处方血型基因/
位置浏览搜索聊天通话消息记录/收货收件紧急联系人/家庭成员配偶子女姓名."""
from src.common.redaction import redact_text, leak_violations, REDACTION_VERSION
from src.common.leak_scan import scan_text, total_hits

V = "Ab3dEf7Gh9Jk2Mn5"
EN = [
    "order number", "invoice number", "tracking number", "policy number",
    "claim number", "reference number", "confirmation number",
    "booking reference", "reservation number", "pnr", "frequent flyer",
    "mileage number", "ip address", "transaction id", "transaction number",
    "payment id", "invoice id", "order id", "shipment id", "tracking id",
    "parcel number", "waybill number", "air waybill", "container number",
    "vin", "license plate", "plate number", "phone number",
    "mobile number", "telephone number", "email address", "home address",
    "mailing address", "billing address", "shipping address",
    "gps coordinates", "date of birth", "birth date", "maiden name",
    "mother maiden name", "salary", "account balance", "credit score",
    "case number", "ticket number", "seat number", "flight number",
    "room number", "batch number", "lot number", "contract number",
    "receipt number", "voucher number", "coupon number",
    "gift card balance", "loyalty points", "reward points", "passport id",
    "visa number", "green card", "work permit", "residence permit",
    "property deed", "land title", "vehicle registration",
    "insurance policy", "bank statement", "tax return", "pay stub",
    "payslip", "medical history", "diagnosis", "prescription",
    "blood type", "genetic data", "dna profile", "location history",
    "browsing history", "search history", "chat history", "call history",
    "message history"]
CN = [
    "订单号", "发票号", "保单号", "理赔号", "合同号", "运单号", "快递单号", "物流单号", "提单号", "箱号",
    "批号", "房号", "座位号", "航班号", "车次号", "预订号", "预约号", "交易号", "流水号", "支付单号",
    "退款单号", "工单号", "案件号", "案号", "出生日期", "生日", "母亲姓名", "工资", "薪资", "收入",
    "存款余额", "账户余额", "信用分", "征信", "经纬度", "实时位置", "定位信息", "车牌", "车辆识别号",
    "签证号", "工作许可", "居留许可", "出生证明", "结婚证", "死亡证明", "房产证", "土地证", "行驶证号",
    "保险单", "银行流水", "纳税申报", "工资单", "病史", "诊断", "处方", "血型", "基因数据", "位置历史",
    "浏览历史", "搜索历史", "聊天记录", "通话记录", "消息记录", "收货人", "收件人", "紧急联系人", "家庭成员",
    "配偶姓名", "子女姓名"]


def test_en_labels_masked_and_scanned():
    for label in EN:
        for sep in [" ", ": ", "="]:
            s = f"{label}{sep}{V}"
            assert V not in redact_text(s), s
            assert leak_violations(s), s
            assert total_hits(scan_text(s)), s


def test_cn_labels_masked_and_scanned():
    for label in CN:
        for sep in [" ", ": ", "="]:
            s = f"{label}{sep}{V}"
            assert V not in redact_text(s), s
            assert leak_violations(s), s
            assert total_hits(scan_text(s)), s


def test_prose_kept_and_rescan_clean():
    for s in ['order number tracking page', 'invoice number format guide', 'tracking number lookup', 'phone number validation rules', 'email address verification page', 'home address form layout', 'date of birth field label', 'salary band review meeting', 'credit score education article', 'case number assignment policy', 'flight number display board', 'room number signage design', 'batch number printing guide', 'green card application process', 'bank statement download page', 'tax return filing deadline', 'medical history form template', 'blood type chart poster', 'location history settings toggle', 'chat history export feature', 'public key fingerprint', 'member number lookup guide', '订单号 查询页面', '发票号 填写说明', '运单号 查询入口', '出生日期 选择器', '工资 发放通知', '信用分 提升指南', '车牌 识别功能', '结婚证 办理指南', '房产证 办理流程', '银行流水 导出页面', '聊天记录 导出功能', '收货人 信息填写', '个人信息 保护政策', '账号 注册说明']:
        assert redact_text(s) == s, s
    assert REDACTION_VERSION == "58"
    out = redact_text(f"order number {V} 订单号 {V} pnr {V}")
    assert not leak_violations(out) and not total_hits(scan_text(out))
