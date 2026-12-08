-- 演示数据：答辩前导入，让统计看板和图表都有内容
-- 用法（先执行过 init.sql）：
--   mysql -u root -p pet_health_system < demo_data.sql
--
-- 仅用于可重置的演示库。重复执行会清空业务数据、重建 owner02 和 owner03 演示账号。
-- 所有日期都基于 CURDATE() 计算，隔多久再导入都不会过期。
--
-- 用户 id 不写死，统一按 username 查，这样 init.sql 的执行顺序变了也不会错。

USE pet_health_system;

-- 兼容尚未启动过后端的演示库及已存在旧版外键的操作日志表。
SET @clear_operation_logs = IF(
  EXISTS (SELECT 1 FROM information_schema.tables
          WHERE table_schema = DATABASE() AND table_name = 'operation_log'),
  'DELETE FROM operation_log',
  'DO 0'
);
PREPARE clear_operation_logs FROM @clear_operation_logs;
EXECUTE clear_operation_logs;
DEALLOCATE PREPARE clear_operation_logs;

DELETE FROM `reminder`;
DELETE FROM `medical_record`;
DELETE FROM `vaccine_record`;
-- 保留外键检查，使已有的成长记录、诊后任务、接诊码和形象配置一并级联清理。
DELETE FROM `pet`;
DELETE FROM `notice`;
ALTER TABLE `pet` AUTO_INCREMENT = 1;
ALTER TABLE `vaccine_record` AUTO_INCREMENT = 1;
ALTER TABLE `medical_record` AUTO_INCREMENT = 1;
ALTER TABLE `reminder` AUTO_INCREMENT = 1;
ALTER TABLE `notice` AUTO_INCREMENT = 1;
DELETE FROM `sys_user` WHERE `username` IN ('owner02', 'owner03');

-- 另外两个宠物主人，用来演示数据隔离。初始密码均为 123456。
INSERT INTO `sys_user` (`username`, `password`, `real_name`, `phone`, `role`, `enable`) VALUES
('owner02', '8d969eef6ecad3c29a3a629280e686cf0c3f5d5a86aff3ca12020c923adc6c92', '陈晓雨', '13900000002', 'owner', 1),
('owner03', '8d969eef6ecad3c29a3a629280e686cf0c3f5d5a86aff3ca12020c923adc6c92', '林子涵', '13900000003', 'owner', 1);

-- 把 id 取到变量里，后面所有 insert 都用它们
SET @owner1  = (SELECT `id` FROM `sys_user` WHERE `username` = 'owner01');
SET @owner2  = (SELECT `id` FROM `sys_user` WHERE `username` = 'owner02');
SET @owner3  = (SELECT `id` FROM `sys_user` WHERE `username` = 'owner03');
SET @doctor1 = (SELECT `id` FROM `sys_user` WHERE `username` = 'doctor01');
SET @doctor2 = (SELECT `id` FROM `sys_user` WHERE `username` = 'doctor02');
SET @admin   = (SELECT `id` FROM `sys_user` WHERE `username` = 'admin');

-- 基础宠物档案
INSERT INTO `pet` (`name`, `species`, `breed`, `sex`, `birthday`, `weight`, `owner_id`, `doctor_id`, `remark`) VALUES
('咪咪', '猫', '中华田园猫', '母', DATE_SUB(CURDATE(), INTERVAL 3 YEAR), 4.20, @owner1, @doctor1, '怕生，来医院要带航空箱'),
('旺财', '狗', '金毛寻回犬', '公', DATE_SUB(CURDATE(), INTERVAL 2 YEAR), 28.50, @owner1, @doctor2, '精力旺盛，每年体检一次'),
('团子', '兔', '垂耳兔', '母', DATE_SUB(CURDATE(), INTERVAL 1 YEAR), 1.80, @owner3, NULL, '胆小，剪指甲要两个人'),
('布丁', '猫', '英国短毛猫', '公', DATE_SUB(CURDATE(), INTERVAL 4 YEAR), 5.60, @owner2, @doctor1, '有鼻炎史'),
('豆豆', '狗', '柯基', '公', DATE_SUB(CURDATE(), INTERVAL 5 YEAR), 12.30, @owner2, NULL, '腰椎不太好，少爬楼梯');

SET @p1 = (SELECT `id` FROM `pet` WHERE `name` = '咪咪' AND `owner_id` = @owner1);
SET @p2 = (SELECT `id` FROM `pet` WHERE `name` = '旺财' AND `owner_id` = @owner1);
SET @p3 = (SELECT `id` FROM `pet` WHERE `name` = '团子' AND `owner_id` = @owner3);
SET @p4 = (SELECT `id` FROM `pet` WHERE `name` = '布丁' AND `owner_id` = @owner2);
SET @p5 = (SELECT `id` FROM `pet` WHERE `name` = '豆豆' AND `owner_id` = @owner2);

-- 疫苗记录：覆盖近期到期、已过期及远期计划。
INSERT INTO `vaccine_record` (`pet_id`, `vaccine_name`, `vaccinate_date`, `next_date`, `hospital`, `batch_no`, `operator_id`, `remark`) VALUES
(@p1, '猫三联', DATE_SUB(CURDATE(), INTERVAL 360 DAY), DATE_ADD(CURDATE(), INTERVAL 5 DAY), '安心宠物医院', 'ML20240315', @doctor1, '一年一次'),
(@p1, '狂犬疫苗', DATE_SUB(CURDATE(), INTERVAL 360 DAY), DATE_ADD(CURDATE(), INTERVAL 5 DAY), '安心宠物医院', 'KQ20240315', @doctor1, NULL),
(@p2, '犬六联', DATE_SUB(CURDATE(), INTERVAL 200 DAY), DATE_ADD(CURDATE(), INTERVAL 165 DAY), '安心宠物医院', 'LL20240620', @doctor1, NULL),
(@p2, '狂犬疫苗', DATE_SUB(CURDATE(), INTERVAL 200 DAY), DATE_ADD(CURDATE(), INTERVAL 165 DAY), '安心宠物医院', 'KQ20240621', @doctor1, NULL),
(@p3, '兔瘟疫苗', DATE_SUB(CURDATE(), INTERVAL 300 DAY), DATE_ADD(CURDATE(), INTERVAL 2 DAY), '安心宠物医院', 'TW20240501', @doctor2, '兔类每年一次'),
(@p4, '猫三联', DATE_SUB(CURDATE(), INTERVAL 90 DAY), DATE_ADD(CURDATE(), INTERVAL 275 DAY), '仁和动物诊所', 'ML20240710', @doctor1, NULL),
(@p5, '犬四联', DATE_SUB(CURDATE(), INTERVAL 400 DAY), DATE_SUB(CURDATE(), INTERVAL 35 DAY), '仁和动物诊所', 'LL20230401', @doctor2, '已到期，待补种');

-- 病历：覆盖近6个月，折线图有起伏；其中两条预置 AI 摘要，演示时不用等模型
INSERT INTO `medical_record` (`pet_id`, `doctor_id`, `visit_date`, `symptom`, `diagnosis`, `treatment`, `medicine`, `cost`, `ai_summary`) VALUES
(@p1, @doctor1, DATE_SUB(CURDATE(), INTERVAL 150 DAY), '频繁抓耳朵，耳道有褐色分泌物', '外耳道炎', '清理耳道，局部用药两周', '洗耳液 + 抗菌滴耳液', 120.00, NULL),
(@p1, @doctor1, DATE_SUB(CURDATE(), INTERVAL 95 DAY), '食欲下降两天，偶有呕吐', '轻度胃炎的肠胃不适', '禁食一天后少量多餐，配合益生菌调理观察一周', '宠物益生菌', 85.00,
 '咪咪因食欲下降和偶发呕吐就诊，医生判断为轻度肠胃不适，没有发现器质性问题。处理方式是先禁食一天，之后少量多餐，同时吃益生菌调理。回家后注意观察精神和排便情况，如果一天内呕吐超过三次或者完全不吃东西，要马上回来复查。'),
(@p2, @doctor2, DATE_SUB(CURDATE(), INTERVAL 120 DAY), '后腿有点瘸，跑起来不明显', '轻度关节劳损', '减少剧烈运动，补充关节营养，一个月后复查', '关节营养膏', 160.00, NULL),
(@p2, @doctor2, DATE_SUB(CURDATE(), INTERVAL 60 DAY), '身上掉毛多，皮肤发红', '季节性皮炎伴轻度瘙痒', '药浴每周一次，避免抓挠，保持环境干燥', '抗菌浴液', 200.00, NULL),
(@p4, @doctor1, DATE_SUB(CURDATE(), INTERVAL 45 DAY), '连续打喷嚏，有清鼻涕', '上呼吸道感染', '口服消炎药五天，注意保暖和饮水', '宠物用阿莫西林克拉维酸钾', 140.00, NULL),
(@p4, @doctor1, DATE_SUB(CURDATE(), INTERVAL 20 DAY), '复诊，喷嚏减少但仍有鼻音', '上呼吸道感染恢复期', '继续观察，不需要再用抗生素', '无', 50.00,
 '布丁这次是上呼吸道感染的复诊，喷嚏次数比上次明显减少，但还是有一点鼻音。医生认为处在恢复期，暂时不用继续吃抗生素。建议保持室内温度稳定、多喝水，一周内如果症状加重或者出现眼部分泌物，再来检查。'),
(@p5, @doctor2, DATE_SUB(CURDATE(), INTERVAL 30 DAY), '走路时后腿发抖，上楼吃力', '腰椎退行性改变早期', '控制体重，避免上下楼梯和跳跃，配合理疗', '关节保健粉', 260.00, NULL),
(@p5, @doctor2, DATE_SUB(CURDATE(), INTERVAL 5 DAY), '夜里咳嗽，白天正常', '气管轻度塌陷（小型犬常见）', '避免项圈改胸背带，控制体重，观察夜间情况', '止咳糖浆（宠物用）', 180.00, NULL);

-- 预置手动提醒，自动提醒由后端定时扫描产生。
INSERT INTO `reminder` (`pet_id`, `user_id`, `type`, `title`, `content`, `remind_date`, `status`, `source`, `source_id`) VALUES
(@p1, @owner1, 'vaccine', '咪咪 的 猫三联 快到期了', CONCAT('下次接种日期 ', DATE_ADD(CURDATE(), INTERVAL 5 DAY), '，别忘了。'), DATE_ADD(CURDATE(), INTERVAL 2 DAY), 0, 'manual',
  (SELECT `id` FROM `vaccine_record` WHERE `pet_id` = @p1 AND `vaccine_name` = '猫三联' LIMIT 1)),
(@p3, @owner3, 'vaccine', '团子 的 兔瘟疫苗 快到期了', CONCAT('下次接种日期 ', DATE_ADD(CURDATE(), INTERVAL 2 DAY), '，别忘了。'), DATE_SUB(CURDATE(), INTERVAL 2 DAY), 0, 'manual',
  (SELECT `id` FROM `vaccine_record` WHERE `pet_id` = @p3 AND `vaccine_name` = '兔瘟疫苗' LIMIT 1)),
(@p2, @owner1, 'checkup', '旺财 该做年度体检了', '满两岁的大型犬建议每年做一次血常规和关节检查。', DATE_ADD(CURDATE(), INTERVAL 10 DAY), 0, 'manual', NULL),
(@p1, @owner1, 'other', '咪咪 驱虫日', '体内驱虫三个月一次，体外驱虫一个月一次。', DATE_SUB(CURDATE(), INTERVAL 5 DAY), 1, 'manual', NULL),
(@p4, @owner2, 'vaccine', '布丁 的 猫三联 快到期了', '下次接种日期还早，先做记录。', DATE_ADD(CURDATE(), INTERVAL 20 DAY), 0, 'manual',
  (SELECT `id` FROM `vaccine_record` WHERE `pet_id` = @p4 AND `vaccine_name` = '猫三联' LIMIT 1));

-- 公告
INSERT INTO `notice` (`title`, `content`, `publisher_id`, `status`) VALUES
('系统上线公告', '宠物健康档案与疫苗提醒系统已上线，欢迎各位宠物主人使用。如有问题请联系系统管理员。', @admin, 1),
('秋季疫苗集中接种安排', '10 月 15 日至 10 月 30 日，本系统合作医院提供猫三联、犬六联集中接种服务，需要的宠物主人可以提前在系统里登记。', @admin, 1),
('关于完善宠物档案提醒', '请各位主人尽量补全宠物的出生日期和体重信息，便于医生在看诊时快速了解基本情况。', @admin, 1),
('系统维护通知（草稿）', '预计下月第一个周末进行数据库维护，具体时间待定。', @admin, 0);

-- 扩展演示场景：幼年宠物、待绑定医生、接种计划及多月复诊。
INSERT INTO `pet` (`name`, `species`, `breed`, `sex`, `birthday`, `weight`, `owner_id`, `doctor_id`, `remark`) VALUES
('小满', '猫', '布偶猫', '母', DATE_SUB(CURDATE(), INTERVAL 5 MONTH), 2.40, @owner1, @doctor1, '幼猫，已开始初次免疫'),
('花卷', '狗', '比熊犬', '公', DATE_SUB(CURDATE(), INTERVAL 1 YEAR), 5.30, @owner1, @doctor2, '定期记录体重'),
('麦芽', '猫', '中华田园猫', '公', DATE_SUB(CURDATE(), INTERVAL 7 YEAR), 5.10, @owner2, @doctor2, '年度体检时复核体重'),
('栗子', '兔', '侏儒兔', '母', DATE_SUB(CURDATE(), INTERVAL 8 MONTH), 1.15, @owner2, NULL, '新建档案，待绑定医生');

SET @kitten = (SELECT id FROM pet WHERE name = '小满' AND owner_id = @owner1);
SET @bichon = (SELECT id FROM pet WHERE name = '花卷' AND owner_id = @owner1);
SET @senior_cat = (SELECT id FROM pet WHERE name = '麦芽' AND owner_id = @owner2);
SET @rabbit = (SELECT id FROM pet WHERE name = '栗子' AND owner_id = @owner2);

INSERT INTO vaccine_record (pet_id, vaccine_name, vaccinate_date, next_date, hospital, batch_no, operator_id, remark) VALUES
(@kitten, '猫三联', DATE_SUB(CURDATE(), INTERVAL 21 DAY), CURDATE(), '安心宠物医院', 'DEMO-ML-01', @doctor1, '今日到期'),
(@bichon, '犬六联', DATE_SUB(CURDATE(), INTERVAL 358 DAY), DATE_ADD(CURDATE(), INTERVAL 7 DAY), '安心宠物医院', 'DEMO-LL-01', @doctor2, '提前七天提醒'),
(@bichon, '狂犬疫苗', DATE_SUB(CURDATE(), INTERVAL 357 DAY), DATE_ADD(CURDATE(), INTERVAL 8 DAY), '安心宠物医院', 'DEMO-KQ-01', @doctor2, '尚未进入七天提醒窗口'),
(@senior_cat, '猫三联', DATE_SUB(CURDATE(), INTERVAL 366 DAY), DATE_SUB(CURDATE(), INTERVAL 1 DAY), '仁和动物诊所', 'DEMO-ML-02', @doctor2, '已过期一天'),
(@senior_cat, '狂犬疫苗', DATE_SUB(CURDATE(), INTERVAL 40 DAY), DATE_ADD(CURDATE(), INTERVAL 325 DAY), '仁和动物诊所', 'DEMO-KQ-02', @doctor2, NULL);

INSERT INTO medical_record (pet_id, doctor_id, visit_date, symptom, diagnosis, treatment, medicine, cost, ai_summary) VALUES
(@kitten, @doctor1, DATE_SUB(CURDATE(), INTERVAL 28 DAY), '初次建档体检', '一般状态稳定', '记录基础体重，建立接种计划', '无', 65.00, NULL),
(@kitten, @doctor1, DATE_SUB(CURDATE(), INTERVAL 7 DAY), '复查饮食与体重', '体重较初诊增加', '持续记录进食和体重', '无', 35.00, NULL),
(@bichon, @doctor2, DATE_SUB(CURDATE(), INTERVAL 110 DAY), '常规体检', '体况稳定', '完成常规检查', '无', 128.00, NULL),
(@bichon, @doctor2, DATE_SUB(CURDATE(), INTERVAL 32 DAY), '体重复核', '体重小幅上升', '安排体重复查', '无', 48.00, NULL),
(@senior_cat, @doctor2, DATE_SUB(CURDATE(), INTERVAL 88 DAY), '年度体检', '一般状态稳定', '完成体检并记录结果', '无', 188.00, NULL),
(@senior_cat, @doctor2, DATE_SUB(CURDATE(), INTERVAL 12 DAY), '复查近期体重', '体重基本稳定', '继续随访', '无', 55.00, NULL);

INSERT INTO reminder (pet_id, user_id, type, title, content, remind_date, status, source, source_id) VALUES
(@kitten, @owner1, 'checkup', '小满幼猫体重复查', '复诊时带上本周体重记录。', DATE_ADD(CURDATE(), INTERVAL 3 DAY), 0, 'manual', NULL),
(@bichon, @owner1, 'other', '花卷已完成本周称重', '本次称重记录已确认。', DATE_SUB(CURDATE(), INTERVAL 3 DAY), 1, 'manual', NULL),
(@senior_cat, @owner2, 'checkup', '麦芽复查预约', '复查时带上上次体检记录。', DATE_ADD(CURDATE(), INTERVAL 14 DAY), 0, 'manual', NULL),
(@rabbit, @owner2, 'other', '栗子待补充档案', '补充照片和近期体重。', CURDATE(), 0, 'manual', NULL);

INSERT INTO notice (title, content, publisher_id, status) VALUES
('查看疫苗计划', '请定期查看疫苗记录中的下次接种日期，并在提醒页面确认已处理事项。', @admin, 1),
('诊后护理功能提示', '医生可布置诊后护理任务，主人可在健康管理页面打卡并查看复核反馈。', @admin, 1);

-- AI 演示用档案：覆盖首次接种、年度加强和带复诊信息的病历摘要。
INSERT INTO pet (name, species, breed, sex, birthday, weight, owner_id, doctor_id, remark) VALUES
('芝麻', '猫', '中华田园猫', '母', DATE_SUB(CURDATE(), INTERVAL 4 MONTH), 1.90, @owner1, @doctor1, '幼猫，有两次接种记录'),
('可可', '狗', '贵宾犬', '公', DATE_SUB(CURDATE(), INTERVAL 3 YEAR), 6.40, @owner3, @doctor2, '已完成近期牙科复诊'),
('年糕', '猫', '英国短毛猫', '母', DATE_SUB(CURDATE(), INTERVAL 6 YEAR), 5.20, @owner3, @doctor1, '记录饮食与体重变化'),
('阿福', '狗', '柴犬', '公', DATE_SUB(CURDATE(), INTERVAL 4 YEAR), 10.80, @owner3, @doctor2, '年度免疫和步态复查');

SET @sesame = (SELECT id FROM pet WHERE name = '芝麻' AND owner_id = @owner1);
SET @cocoa = (SELECT id FROM pet WHERE name = '可可' AND owner_id = @owner3);
SET @ricecake = (SELECT id FROM pet WHERE name = '年糕' AND owner_id = @owner3);
SET @afu = (SELECT id FROM pet WHERE name = '阿福' AND owner_id = @owner3);

INSERT INTO vaccine_record (pet_id, vaccine_name, vaccinate_date, next_date, hospital, batch_no, operator_id, remark) VALUES
(@sesame, '猫三联', DATE_SUB(CURDATE(), INTERVAL 40 DAY), DATE_SUB(CURDATE(), INTERVAL 19 DAY), '安心宠物医院', 'DEMO-ZM-01', @doctor1, '基础免疫第一针，后续已接种'),
(@sesame, '猫三联', DATE_SUB(CURDATE(), INTERVAL 19 DAY), DATE_ADD(CURDATE(), INTERVAL 2 DAY), '安心宠物医院', 'DEMO-ZM-02', @doctor1, '基础免疫第二针'),
(@cocoa, '犬六联', DATE_SUB(CURDATE(), INTERVAL 360 DAY), DATE_ADD(CURDATE(), INTERVAL 5 DAY), '安心宠物医院', 'DEMO-KK-01', @doctor2, '年度复核在即'),
(@cocoa, '狂犬疫苗', DATE_SUB(CURDATE(), INTERVAL 80 DAY), DATE_ADD(CURDATE(), INTERVAL 285 DAY), '安心宠物医院', 'DEMO-KK-02', @doctor2, NULL),
(@ricecake, '猫三联', DATE_SUB(CURDATE(), INTERVAL 367 DAY), DATE_SUB(CURDATE(), INTERVAL 2 DAY), '仁和动物诊所', 'DEMO-NG-01', @doctor1, '待联系诊所确认安排'),
(@ricecake, '狂犬疫苗', DATE_SUB(CURDATE(), INTERVAL 100 DAY), DATE_ADD(CURDATE(), INTERVAL 265 DAY), '仁和动物诊所', 'DEMO-NG-02', @doctor1, NULL),
(@afu, '犬六联', DATE_SUB(CURDATE(), INTERVAL 355 DAY), DATE_ADD(CURDATE(), INTERVAL 10 DAY), '仁和动物诊所', 'DEMO-AF-01', @doctor2, NULL),
(@afu, '狂犬疫苗', DATE_SUB(CURDATE(), INTERVAL 363 DAY), DATE_ADD(CURDATE(), INTERVAL 2 DAY), '仁和动物诊所', 'DEMO-AF-02', @doctor2, NULL);

INSERT INTO medical_record (pet_id, doctor_id, visit_date, symptom, diagnosis, treatment, medicine, cost, ai_summary) VALUES
(@sesame, @doctor1, DATE_SUB(CURDATE(), INTERVAL 42 DAY), '初次建档，主人希望确认饮食和接种安排', '建档体检，精神及食欲稳定', '登记基础体重，按诊所安排开始免疫', '无', 68.00, NULL),
(@sesame, @doctor1, DATE_SUB(CURDATE(), INTERVAL 3 DAY), '复核体重及食量，换粮后偶有软便', '换粮后的轻度消化不适', '记录排便和食量，按医生安排复查', '无', 42.00, NULL),
(@cocoa, @doctor2, DATE_SUB(CURDATE(), INTERVAL 24 DAY), '口气重，咀嚼较慢', '牙结石伴轻度牙龈炎', '完成口腔检查和洁牙，安排复诊', '无', 320.00, NULL),
(@cocoa, @doctor2, DATE_SUB(CURDATE(), INTERVAL 6 DAY), '洁牙后复查，进食速度恢复', '牙龈红肿较上次减轻', '继续记录进食情况，在下次体检时复核口腔', '无', 45.00, '可可在洁牙后复查，进食速度已恢复，牙龈红肿较上次减轻。医生安排继续记录进食情况，并在下次体检时复核口腔。'),
(@ricecake, @doctor1, DATE_SUB(CURDATE(), INTERVAL 52 DAY), '近期活动减少，体重有所增加', '体况评分偏高', '记录每日进食和活动情况，安排体重复核', '无', 92.00, NULL),
(@ricecake, @doctor1, DATE_SUB(CURDATE(), INTERVAL 9 DAY), '带家庭称重记录复诊', '体重较初诊略降，精神和食欲稳定', '继续记录体重，下次复查时带上记录', '无', 52.00, NULL),
(@afu, @doctor2, DATE_SUB(CURDATE(), INTERVAL 33 DAY), '长距离散步后右后腿短暂跛行', '运动后步态异常，初次检查未见明显肿胀', '记录散步时长和步态，安排复诊', '无', 135.00, NULL),
(@afu, @doctor2, DATE_SUB(CURDATE(), INTERVAL 4 DAY), '日常步行时未再出现跛行', '静息检查步态平稳', '保留活动记录，症状再现时联系接诊医生', '无', 55.00, NULL);

INSERT INTO reminder (pet_id, user_id, type, title, content, remind_date, status, source, source_id) VALUES
(@sesame, @owner1, 'checkup', '芝麻软便随访', '复诊时带上近期食量和排便记录。', DATE_ADD(CURDATE(), INTERVAL 3 DAY), 0, 'manual', NULL),
(@sesame, @owner1, 'other', '芝麻本周称重', '成长档案补充本周体重。', DATE_SUB(CURDATE(), INTERVAL 1 DAY), 1, 'manual', NULL),
(@cocoa, @owner3, 'checkup', '可可口腔检查', '下次体检时复核洁牙后的口腔情况。', DATE_ADD(CURDATE(), INTERVAL 21 DAY), 0, 'manual', NULL),
(@ricecake, @owner3, 'checkup', '年糕体重复核', '携带最近两周的称重记录。', DATE_ADD(CURDATE(), INTERVAL 8 DAY), 0, 'manual', NULL),
(@afu, @owner3, 'other', '阿福活动记录', '整理近期散步时长和步态记录。', CURDATE(), 0, 'manual', NULL),
(@afu, @owner3, 'checkup', '阿福已完成步态复查', '已在病历中记录本次复查情况。', DATE_SUB(CURDATE(), INTERVAL 4 DAY), 1, 'manual', NULL);
