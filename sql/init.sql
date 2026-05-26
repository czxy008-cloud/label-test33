-- =============================================
-- 个人健康数据追踪系统 - 数据库初始化脚本
-- 数据库: PostgreSQL
-- 作者: Health Tracker API
-- 日期: 2026-05-26
-- =============================================


-- =============================================
-- 数据库创建（如已存在请跳过）
-- =============================================
-- CREATE DATABASE health_tracker WITH ENCODING 'UTF8';


-- =============================================
-- 删除已存在的表（按依赖顺序，重新初始化时使用）
-- =============================================
DROP TABLE IF EXISTS exercises CASCADE;
DROP TABLE IF EXISTS daily_records CASCADE;
DROP TABLE IF EXISTS verification_codes CASCADE;
DROP TABLE IF EXISTS users CASCADE;


-- =============================================
-- 表: users
-- 说明: 用户基础信息表，存储注册用户的邮箱、加密密码、昵称等
-- =============================================
CREATE TABLE users (
    id              SERIAL          PRIMARY KEY,                        -- 用户唯一标识，自增主键
    email           VARCHAR(255)    NOT NULL UNIQUE,                    -- 用户邮箱，唯一且非空，用于登录
    hashed_password VARCHAR(255)    NOT NULL,                           -- 经过bcrypt加密的用户密码，不存储明文
    nickname        VARCHAR(50),                                        -- 用户昵称，可空
    is_active       BOOLEAN         NOT NULL DEFAULT TRUE,              -- 账号是否启用，默认启用，可用于逻辑删除或禁用
    created_at      TIMESTAMPTZ     NOT NULL DEFAULT NOW(),             -- 记录创建时间（带时区），默认当前时间
    updated_at      TIMESTAMPTZ     NOT NULL DEFAULT NOW()              -- 记录更新时间（带时区），默认当前时间
);

-- 为邮箱字段添加索引以加速登录查询
CREATE INDEX idx_users_email ON users(email);

-- 添加表注释
COMMENT ON TABLE users IS '用户基础信息表';
COMMENT ON COLUMN users.id IS '用户唯一标识';
COMMENT ON COLUMN users.email IS '用户邮箱，唯一且非空';
COMMENT ON COLUMN users.hashed_password IS 'bcrypt加密后的用户密码';
COMMENT ON COLUMN users.nickname IS '用户昵称';
COMMENT ON COLUMN users.is_active IS '账号是否启用，TRUE=启用，FALSE=禁用';
COMMENT ON COLUMN users.created_at IS '记录创建时间';
COMMENT ON COLUMN users.updated_at IS '记录更新时间';


-- =============================================
-- 表: verification_codes
-- 说明: 邮箱验证码表，存储注册和登录时发送的验证码及其过期时间
-- =============================================
CREATE TABLE verification_codes (
    id          SERIAL          PRIMARY KEY,                             -- 验证码记录唯一标识
    email       VARCHAR(255)    NOT NULL,                               -- 接收验证码的邮箱地址
    code        VARCHAR(6)      NOT NULL,                               -- 6位数字验证码
    purpose     VARCHAR(20)     NOT NULL,                               -- 验证码用途：register=注册，login=登录
    expires_at  TIMESTAMPTZ     NOT NULL,                               -- 验证码过期时间（带时区）
    used        BOOLEAN         NOT NULL DEFAULT FALSE,                 -- 是否已使用，防止重复使用
    created_at  TIMESTAMPTZ     NOT NULL DEFAULT NOW()                  -- 验证码生成时间
);

-- 添加索引加速按邮箱和用途查询未使用的验证码
CREATE INDEX idx_verification_codes_email_purpose ON verification_codes(email, purpose, used);

COMMENT ON TABLE verification_codes IS '邮箱验证码表';
COMMENT ON COLUMN verification_codes.id IS '验证码记录唯一标识';
COMMENT ON COLUMN verification_codes.email IS '接收验证码的邮箱';
COMMENT ON COLUMN verification_codes.code IS '6位数字验证码';
COMMENT ON COLUMN verification_codes.purpose IS '验证码用途：register或login';
COMMENT ON COLUMN verification_codes.expires_at IS '验证码过期时间';
COMMENT ON COLUMN verification_codes.used IS '是否已使用，TRUE=已使用，FALSE=未使用';
COMMENT ON COLUMN verification_codes.created_at IS '验证码生成时间';


-- =============================================
-- 表: daily_records
-- 说明: 每日体征记录表，存储用户每天的体重、血压、血糖等健康指标
-- =============================================
CREATE TABLE daily_records (
    id              SERIAL          PRIMARY KEY,                         -- 体征记录唯一标识
    user_id         INTEGER         NOT NULL REFERENCES users(id) ON DELETE CASCADE,  -- 所属用户ID，外键关联users表，用户删除时级联删除
    record_date     TIMESTAMPTZ     NOT NULL,                           -- 体征记录日期（带时区），用户可补录历史数据
    weight          DOUBLE PRECISION,                                    -- 体重，单位：千克(kg)，可空
    systolic        INTEGER,                                             -- 收缩压（高压），单位：毫米汞柱(mmHg)，可空
    diastolic       INTEGER,                                             -- 舒张压（低压），单位：毫米汞柱(mmHg)，可空
    blood_sugar     DOUBLE PRECISION,                                    -- 空腹血糖，单位：毫摩尔每升(mmol/L)，可空
    is_abnormal     BOOLEAN         NOT NULL DEFAULT FALSE,              -- 是否存在异常指标，TRUE=存在异常，FALSE=全部正常
    abnormal_notes  TEXT,                                                 -- 异常说明文本，记录具体哪些指标超出正常范围
    created_at      TIMESTAMPTZ     NOT NULL DEFAULT NOW(),              -- 记录创建时间
    updated_at      TIMESTAMPTZ     NOT NULL DEFAULT NOW()               -- 记录更新时间
);

-- 添加索引加速按用户和日期范围查询体征数据
CREATE INDEX idx_daily_records_user_date ON daily_records(user_id, record_date);
CREATE INDEX idx_daily_records_abnormal ON daily_records(user_id, is_abnormal);

COMMENT ON TABLE daily_records IS '每日体征记录表';
COMMENT ON COLUMN daily_records.id IS '体征记录唯一标识';
COMMENT ON COLUMN daily_records.user_id IS '所属用户ID，外键关联users';
COMMENT ON COLUMN daily_records.record_date IS '体征记录日期';
COMMENT ON COLUMN daily_records.weight IS '体重(kg)';
COMMENT ON COLUMN daily_records.systolic IS '收缩压-高压(mmHg)';
COMMENT ON COLUMN daily_records.diastolic IS '舒张压-低压(mmHg)';
COMMENT ON COLUMN daily_records.blood_sugar IS '空腹血糖(mmol/L)';
COMMENT ON COLUMN daily_records.is_abnormal IS '是否存在异常指标';
COMMENT ON COLUMN daily_records.abnormal_notes IS '异常说明文本';
COMMENT ON COLUMN daily_records.created_at IS '记录创建时间';
COMMENT ON COLUMN daily_records.updated_at IS '记录更新时间';


-- =============================================
-- 表: exercises
-- 说明: 运动记录表，存储用户的运动类型、时长、消耗卡路里等数据
-- =============================================
CREATE TABLE exercises (
    id                  SERIAL          PRIMARY KEY,                     -- 运动记录唯一标识
    user_id             INTEGER         NOT NULL REFERENCES users(id) ON DELETE CASCADE,  -- 所属用户ID，外键关联users表
    exercise_type       VARCHAR(50)     NOT NULL,                       -- 运动类型，如：跑步、游泳、骑行、力量训练等
    duration_minutes    INTEGER         NOT NULL,                       -- 运动时长，单位：分钟
    calories_burned     DOUBLE PRECISION,                                -- 消耗卡路里，单位：千卡(kcal)，可空
    exercise_date       TIMESTAMPTZ     NOT NULL,                       -- 运动发生日期（带时区）
    notes               TEXT,                                             -- 运动备注信息，可空
    created_at          TIMESTAMPTZ     NOT NULL DEFAULT NOW()          -- 记录创建时间
);

-- 添加索引加速按用户和日期查询运动记录
CREATE INDEX idx_exercises_user_date ON exercises(user_id, exercise_date);

COMMENT ON TABLE exercises IS '运动记录表';
COMMENT ON COLUMN exercises.id IS '运动记录唯一标识';
COMMENT ON COLUMN exercises.user_id IS '所属用户ID，外键关联users';
COMMENT ON COLUMN exercises.exercise_type IS '运动类型';
COMMENT ON COLUMN exercises.duration_minutes IS '运动时长(分钟)';
COMMENT ON COLUMN exercises.calories_burned IS '消耗卡路里(kcal)';
COMMENT ON COLUMN exercises.exercise_date IS '运动发生日期';
COMMENT ON COLUMN exercises.notes IS '运动备注信息';
COMMENT ON COLUMN exercises.created_at IS '记录创建时间';


-- =============================================
-- 自动更新时间触发器函数
-- 说明: 当users和daily_records表的记录被UPDATE时，自动更新updated_at字段为当前时间
-- =============================================
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- 为users表创建updated_at自动更新触发器
CREATE TRIGGER trigger_users_updated_at
    BEFORE UPDATE ON users
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- 为daily_records表创建updated_at自动更新触发器
CREATE TRIGGER trigger_daily_records_updated_at
    BEFORE UPDATE ON daily_records
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();


-- =============================================
-- 初始管理员用户（可选，用于测试）
-- 密码: admin123（bcrypt加密）
-- 生成方式: passlib.hash.bcrypt.hash("admin123")
-- =============================================
-- INSERT INTO users (email, hashed_password, nickname)
-- VALUES ('admin@example.com', '$2b$12$CwU8Bv7UqZ5oYx6FhQqMGO3vZ4eH8kL9jW1nN0pP2qR3sT5uV7wXy', '管理员');