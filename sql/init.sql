-- 调研任务表：保存任务基本信息、执行状态和最终报告
CREATE TABLE IF NOT EXISTS research_tasks (
    -- 任务唯一标识，与 LangGraph 的 thread_id 对应
    thread_id VARCHAR(36) PRIMARY KEY,

    -- 用户输入的调研主题
    topic TEXT NOT NULL,

    -- 任务状态
    status VARCHAR(20) NOT NULL DEFAULT 'pending',

    -- 最终生成的调研报告
    report TEXT,

    citation_verification JSONB,

    -- 任务失败时记录的错误信息
    error TEXT,

    -- 创建时间
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    -- 更新时间
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    token_usage JSONB

    -- 限制任务状态只能是以下四种
    CHECK (
        status IN ('pending', 'running', 'completed', 'failed')
    )
);