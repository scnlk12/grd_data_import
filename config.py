"""配置文件"""

__all__ = [
    "LogLevel",
    "LogConfig",
]

from enum import Enum


class BaseConfig:
    """基础配置类"""

    def __setattr__(self, key, value):
        """对于不同类型的变量不可以赋值"""
        if key in self.__dict__:
            if isinstance(value, type(self.__dict__[key])) or self.__dict__[key] is None:
                self.__dict__[key] = value
        else:
            self.__dict__[key] = value

    def load_data_from_dict(self, d: dict):
        """从字典读入数据"""
        for key in d:
            if key not in self.__dict__:
                continue
            if isinstance(d[key], type(self.__dict__[key])) or self.__dict__[key] is None:
                # 如果类别相同直接就可以改变原始值
                self.__dict__[key] = d[key]
            elif isinstance(self.__dict__[key], Enum):
                # 如果对象中的值是枚举对象，但是字典不是，那么就尝试反序列化
                if d[key] in type(self.__dict__[key]).__members__:
                    self.__dict__[key] = type(self.__dict__[key]).__members__[d[key]]
                else:
                    try:
                        self.__dict__[key] = type(self.__dict__[key])(d[key])
                    except ValueError:
                        continue
            elif isinstance(self.__dict__[key], BaseConfig) and isinstance(d[key], dict):
                # 如果成员是一个配置类，那么继续调用其的字典导入数据
                self.__dict__[key].load_data_from_dict(d[key])
            # 对于float和int可以互相转化
            elif isinstance(self.__dict__[key], float) and isinstance(d[key], int):
                self.__dict__[key] = float(d[key])
            elif isinstance(self.__dict__[key], int) and isinstance(d[key], float):
                self.__dict__[key] = int(d[key])


class LogLevel(Enum):
    debug = 0
    info = 1
    warning = 2
    error = 3
    fatal = 4


class LogConfig(BaseConfig):
    """日志的配置类"""

    def __init__(self):
        self.log_dir: str = 'log'
        self.reserve_days: int = 15
        self.log_level: LogLevel = LogLevel.info
        self.write_to_console: bool = True
        self.write_to_file: bool = True
        self.file_format: str = '${year}-${month}-${day}.log'
        self.log_format: str = '${year}-${month}-${day} ${hour}:${minute}:${second}.${microsecond} - ' \
                               '[${log_level}] - ${file_path}@${code_line} - ${message}'
        self.log_refresh_seconds: float = 0.1
