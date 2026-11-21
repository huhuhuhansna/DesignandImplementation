-- 宠物健康档案系统 v2 数据库迁移脚本
-- 添加：接诊码、头像配置、操作日志
-- 仅用于尚无 pet.doctor_assigned_time 的旧库。当前 init.sql 已包含该字段，
-- 新库由后端启动时自动创建接诊码、头像配置和操作日志表。

USE pet_health_system;

SET FOREIGN_KEY_CHECKS = 0;

-- 1. 扩展 pet 表：添加接诊时间
ALTER TABLE `pet` ADD COLUMN `doctor_assigned_time` DATETIME DEFAULT NULL COMMENT '接诊医生分配时间' AFTER `doctor_id`;
ALTER TABLE `pet` ADD INDEX `idx_pet_doctor_time` (`doctor_assigned_time`);

-- 2. 接诊码表
DROP TABLE IF EXISTS `consultation_code`;
CREATE TABLE `consultation_code` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `pet_id` INT NOT NULL COMMENT '宠物ID',
  `code` VARCHAR(20) NOT NULL UNIQUE COMMENT '一次性接诊码',
  `used_by` INT DEFAULT NULL COMMENT '被哪个医生使用',
  `used_time` DATETIME DEFAULT NULL COMMENT '使用时间',
  `expires_at` DATETIME NOT NULL COMMENT '过期时间（生成后30分钟）',
  `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_cons_code` (`code`),
  KEY `idx_cons_pet` (`pet_id`),
  KEY `idx_cons_used` (`used_by`),
  CONSTRAINT `fk_cons_pet` FOREIGN KEY (`pet_id`) REFERENCES `pet` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_cons_user` FOREIGN KEY (`used_by`) REFERENCES `sys_user` (`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='接诊码表';

-- 3. 宠物头像配置表
DROP TABLE IF EXISTS `pet_avatar_config`;
CREATE TABLE `pet_avatar_config` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `pet_id` INT NOT NULL UNIQUE COMMENT '宠物ID',
  `template` VARCHAR(20) DEFAULT 'cat' COMMENT '模板：cat/dog/default',
  `photo_path` VARCHAR(255) DEFAULT NULL COMMENT '裁剪后的照片路径',
  `fur_color` VARCHAR(20) DEFAULT 'default' COMMENT '毛色代码',
  `ear_style` VARCHAR(20) DEFAULT 'default' COMMENT '耳朵样式',
  `collar_color` VARCHAR(20) DEFAULT 'default' COMMENT '项圈颜色',
  `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `update_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_avatar_pet` (`pet_id`),
  CONSTRAINT `fk_avatar_pet` FOREIGN KEY (`pet_id`) REFERENCES `pet` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='宠物头像配置表';

-- 4. 操作日志表
DROP TABLE IF EXISTS `operation_log`;
CREATE TABLE `operation_log` (
  `id` BIGINT NOT NULL AUTO_INCREMENT,
  `user_id` INT NOT NULL COMMENT '执行用户',
  `action` VARCHAR(50) NOT NULL COMMENT '操作类型',
  `resource_type` VARCHAR(30) NOT NULL COMMENT '资源类型',
  `resource_id` INT DEFAULT NULL COMMENT '资源ID',
  `pet_id` INT DEFAULT NULL COMMENT '关联宠物ID',
  `details` JSON DEFAULT NULL COMMENT '变更详情',
  `status` VARCHAR(20) DEFAULT 'success' COMMENT 'success/failed',
  `reason` VARCHAR(200) DEFAULT NULL COMMENT '失败原因',
  `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_log_user` (`user_id`),
  KEY `idx_log_pet` (`pet_id`),
  KEY `idx_log_action` (`action`),
  KEY `idx_log_time` (`create_time`),
  CONSTRAINT `fk_log_user` FOREIGN KEY (`user_id`) REFERENCES `sys_user` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_log_pet` FOREIGN KEY (`pet_id`) REFERENCES `pet` (`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='操作日志表';

SET FOREIGN_KEY_CHECKS = 1;
