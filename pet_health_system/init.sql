-- 宠物健康档案与疫苗提醒系统 建库脚本
-- MySQL 8.0，执行前先确认 root 密码和 .env 里一致
-- 用法: mysql -u root -p < init.sql
--
-- 注意：这里的 password 值是【裸 sha256】，仅用于第一次导入。
-- 用户第一次登录成功后，后端会自动把密码升级成加盐 PBKDF2 格式。

CREATE DATABASE IF NOT EXISTS pet_health_system
  DEFAULT CHARACTER SET utf8mb4
  COLLATE utf8mb4_general_ci;

USE pet_health_system;

SET FOREIGN_KEY_CHECKS = 0;

-- 这些表由后端启动时创建，重建演示库时先清理旧数据及外键。
DROP TABLE IF EXISTS `care_checkin`, `care_task`, `weight_record`;
DROP TABLE IF EXISTS `consultation_code`, `pet_avatar_config`, `operation_log`;

-- 用户表
DROP TABLE IF EXISTS `sys_user`;
CREATE TABLE `sys_user` (
  `id`          INT          NOT NULL AUTO_INCREMENT COMMENT '主键',
  `username`    VARCHAR(50)  NOT NULL COMMENT '登录名',
  `password`    VARCHAR(255) NOT NULL COMMENT 'pbkdf2 加盐哈希，兼容老 sha256',
  `real_name`   VARCHAR(50)  DEFAULT NULL COMMENT '真实姓名',
  `phone`       VARCHAR(20)  DEFAULT NULL COMMENT '手机号',
  `role`        VARCHAR(20)  NOT NULL DEFAULT 'owner' COMMENT 'owner主人/doctor医生/admin管理员',
  `enable`      TINYINT(1)   NOT NULL DEFAULT 1 COMMENT '1启用 0禁用',
  `create_time` DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_username` (`username`),
  KEY `idx_user_role` (`role`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户表';

-- 宠物档案
DROP TABLE IF EXISTS `pet`;
CREATE TABLE `pet` (
  `id`          INT          NOT NULL AUTO_INCREMENT,
  `name`        VARCHAR(50)  NOT NULL COMMENT '宠物名',
  `species`     VARCHAR(20)  NOT NULL DEFAULT '猫' COMMENT '种类',
  `breed`       VARCHAR(50)  DEFAULT NULL COMMENT '具体品种',
  `sex`         VARCHAR(10)  DEFAULT '未知' COMMENT '公/母/未知',
  `birthday`    DATE         DEFAULT NULL,
  `weight`      DECIMAL(5,2) DEFAULT NULL COMMENT '体重kg',
  `photo`       VARCHAR(255) DEFAULT NULL COMMENT '照片相对路径',
  `owner_id`    INT          NOT NULL COMMENT '所属主人',
  `doctor_id`   INT          DEFAULT NULL COMMENT '接诊医生',
  `doctor_assigned_time` DATETIME DEFAULT NULL COMMENT '接诊医生分配时间',
  `remark`      VARCHAR(500) DEFAULT NULL,
  `create_time` DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_pet_owner` (`owner_id`),
  KEY `idx_pet_doctor` (`doctor_id`),
  CONSTRAINT `fk_pet_owner`  FOREIGN KEY (`owner_id`)  REFERENCES `sys_user` (`id`),
  CONSTRAINT `fk_pet_doctor` FOREIGN KEY (`doctor_id`) REFERENCES `sys_user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='宠物档案表';

-- 疫苗记录
DROP TABLE IF EXISTS `vaccine_record`;
CREATE TABLE `vaccine_record` (
  `id`             INT          NOT NULL AUTO_INCREMENT,
  `pet_id`         INT          NOT NULL,
  `vaccine_name`   VARCHAR(100) NOT NULL COMMENT '疫苗名称',
  `vaccinate_date` DATE         NOT NULL COMMENT '接种日期',
  `next_date`      DATE         DEFAULT NULL COMMENT '下次接种日期',
  `hospital`       VARCHAR(100) DEFAULT NULL,
  `batch_no`       VARCHAR(50)  DEFAULT NULL COMMENT '疫苗批号',
  `operator_id`    INT          DEFAULT NULL COMMENT '登记人',
  `remark`         VARCHAR(500) DEFAULT NULL,
  `create_time`    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_vac_pet` (`pet_id`),
  KEY `idx_vac_next_date` (`next_date`),
  CONSTRAINT `fk_vac_pet` FOREIGN KEY (`pet_id`) REFERENCES `pet` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='疫苗记录表';

-- 病历
DROP TABLE IF EXISTS `medical_record`;
CREATE TABLE `medical_record` (
  `id`          INT           NOT NULL AUTO_INCREMENT,
  `pet_id`      INT           NOT NULL,
  `doctor_id`   INT           DEFAULT NULL COMMENT '接诊医生',
  `visit_date`  DATE          NOT NULL COMMENT '就诊日期',
  `symptom`     VARCHAR(500)  DEFAULT NULL COMMENT '症状',
  `diagnosis`   VARCHAR(500)  DEFAULT NULL COMMENT '诊断',
  `treatment`   TEXT          COMMENT '治疗方案',
  `medicine`    VARCHAR(500)  DEFAULT NULL COMMENT '用药',
  `cost`        DECIMAL(10,2) DEFAULT 0.00 COMMENT '费用',
  `ai_summary`  TEXT          COMMENT 'AI病历摘要',
  `create_time` DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_med_pet` (`pet_id`),
  KEY `idx_med_doctor` (`doctor_id`),
  CONSTRAINT `fk_med_pet` FOREIGN KEY (`pet_id`) REFERENCES `pet` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='病历表';

-- 提醒
DROP TABLE IF EXISTS `reminder`;
CREATE TABLE `reminder` (
  `id`          INT          NOT NULL AUTO_INCREMENT,
  `pet_id`      INT          NOT NULL,
  `user_id`     INT          NOT NULL COMMENT '接收人',
  `type`        VARCHAR(20)  NOT NULL DEFAULT 'vaccine' COMMENT 'vaccine/checkup/other',
  `title`       VARCHAR(100) NOT NULL,
  `content`     VARCHAR(500) DEFAULT NULL,
  `remind_date` DATE         NOT NULL COMMENT '提醒日期',
  `status`      TINYINT(1)   NOT NULL DEFAULT 0 COMMENT '0未读 1已读',
  `source`      VARCHAR(20)  NOT NULL DEFAULT 'manual' COMMENT 'manual手动/auto定时',
  `source_id`   INT          DEFAULT NULL COMMENT '来源疫苗记录id，定时任务去重用',
  `create_time` DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_rem_user` (`user_id`),
  KEY `idx_rem_date_status` (`remind_date`, `status`),
  KEY `idx_rem_source_id` (`source_id`),
  CONSTRAINT `fk_rem_pet` FOREIGN KEY (`pet_id`) REFERENCES `pet` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='提醒消息表';

-- 公告
DROP TABLE IF EXISTS `notice`;
CREATE TABLE `notice` (
  `id`           INT          NOT NULL AUTO_INCREMENT,
  `title`        VARCHAR(100) NOT NULL,
  `content`      TEXT         NOT NULL,
  `publisher_id` INT          NOT NULL,
  `status`       TINYINT(1)   NOT NULL DEFAULT 1 COMMENT '1发布 0草稿',
  `create_time`  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `update_time`  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_notice_status` (`status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='公告表';

SET FOREIGN_KEY_CHECKS = 1;

-- ============ 初始化数据 ============
-- 管理员 admin / admin123
INSERT INTO `sys_user` (`username`, `password`, `real_name`, `phone`, `role`, `enable`)
VALUES ('admin', '240be518fabd2724ddb6f04eeb1da5967448d7e831c08c8fa822809f74c720a9', '系统管理员', '13800000000', 'admin', 1);

-- 医生 doctor01 / 123456，doctor02 / 123456
INSERT INTO `sys_user` (`username`, `password`, `real_name`, `phone`, `role`, `enable`) VALUES
('doctor01', '8d969eef6ecad3c29a3a629280e686cf0c3f5d5a86aff3ca12020c923adc6c92', '张医生', '13800000001', 'doctor', 1),
('doctor02', '8d969eef6ecad3c29a3a629280e686cf0c3f5d5a86aff3ca12020c923adc6c92', '李医生', '13800000002', 'doctor', 1);

-- 主人 owner01 / 123456
INSERT INTO `sys_user` (`username`, `password`, `real_name`, `phone`, `role`, `enable`)
VALUES ('owner01', '8d969eef6ecad3c29a3a629280e686cf0c3f5d5a86aff3ca12020c923adc6c92', '王小明', '13900000001', 'owner', 1);

-- 一条示例公告
INSERT INTO `notice` (`title`, `content`, `publisher_id`, `status`)
VALUES ('系统上线公告', '宠物健康档案与疫苗提醒系统已上线，欢迎各位宠物主人使用。如有问题请联系系统管理员。', 1, 1);
