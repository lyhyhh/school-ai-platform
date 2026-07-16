"""数据库 Base 声明"""

from db.session import Base

# 导入所有模型确保它们被注册到 Base.metadata
from modules.accounts.models import User, Role
from modules.wendy.models import NoticeTemplate, Notice, Teacher, Timetable, Leave, Substitute
from modules.audit.models import AuditLog
from modules.wendy.agents.models import AgentRun, AgentStep
