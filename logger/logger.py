"""日志"""
import os
import re
import threading
import time
import traceback
from datetime import datetime, date, timedelta

from config import LogConfig, LogLevel
from wrapper import async_function

__all__ = [
    "Logger",
]


class Logger:
    """日志类"""

    def __init__(self):
        self.__log_config: LogConfig = LogConfig()
        self.lock = threading.RLock()  # 同步锁
        self.queue: list[tuple[str, datetime]] = []  # 日志消息队列
        self.close_state: bool = True  # 是否要关闭服务了

    def load_config(self, log_config: LogConfig):
        """加载配置"""
        self.__log_config = log_config

    def start(self):
        """开启异步函数"""
        if self.close_state:
            self.close_state = False
            self.log_to_file()

    def stop(self):
        """结束异步函数"""
        # 停止日志服务的时候等待一定的时间，保证日志IO写入完成
        time.sleep(self.__log_config.log_refresh_seconds * 1.5)
        self.close_state = True

    @async_function
    def log_to_file(self):
        while True:
            if self.close_state:
                break
            if not os.path.exists(self.__log_config.log_dir) or not os.path.isdir(self.__log_config.log_dir):
                self.info("创建日志目录：%s" % self.__log_config.log_dir)
                os.mkdir(self.__log_config.log_dir)
            self.lock.acquire()
            queue = self.queue
            self.queue = []
            self.lock.release()
            f = None
            file_date: date = date.today() - timedelta(days=1)
            for message_data in queue:
                message: str = message_data[0]
                log_time: datetime = message_data[1]
                if log_time.date() != file_date:
                    # 如果日志切换了日期那么就需要重新打开文件
                    if f is not None:
                        f.close()
                    file_path = self.__log_config.file_format \
                        .replace('${year}', str(log_time.year)) \
                        .replace('${month}', str(log_time.month)) \
                        .replace('${day}', str(log_time.day))
                    f = open(os.path.join(self.__log_config.log_dir, file_path), 'a', encoding='utf8')
                    # 判断日志文件夹内的文件，如果文件的命名符合"self.__log_config.file_format"那么就会保留创建时间超过期限的文件
                    # 如果保留天数不是大于0的值，那么也必要判断了
                    if self.__log_config.reserve_days > 0:
                        file_list: list[str] = os.listdir(self.__log_config.log_dir)
                        re_match: str = self.__log_config.file_format \
                            .replace('${year}', '[0-9]{4}') \
                            .replace('${month}', '[0-2]{1,2}') \
                            .replace('${day}', '[0-9]{1,2}')
                        now: datetime = datetime.now()
                        for file_name in file_list:
                            path = os.path.join(self.__log_config.log_dir, file_name)
                            # 不对文件夹做处理
                            if os.path.isdir(path):
                                continue
                            # 判断名字是否符合规范
                            if not re.search('^' + re_match + '$', file_name):
                                continue
                            ctime = os.path.getctime(path)
                            create_time = datetime.fromtimestamp(ctime)
                            if (now - create_time).total_seconds() // (3600 * 24) > self.__log_config.reserve_days:
                                self.info('自动删除日志：' + path)
                                os.remove(path)
                if self.__log_config.write_to_file:
                    f.write(message + '\n')
                if self.__log_config.write_to_console:
                    print(message)
            if f is not None:
                f.close()
            # 这里不用asyncio.sleep，@async_function本身是多线程的
            time.sleep(self.__log_config.log_refresh_seconds)

    def __log(self, level: LogLevel, msg: str):
        # 对于不是str类型的日志消息转为str类型
        if not isinstance(msg, str):
            msg = str(msg)
        # 获取函数调用栈，补加msg的调用时间等信息
        function_stack = traceback.extract_stack()
        last_call = function_stack[-3]
        now = datetime.now()
        log_message = self.__log_config.log_format \
            .replace('${year}', str(now.year)) \
            .replace('${month}', '%02d' % now.month) \
            .replace('${day}', '%02d' % now.day) \
            .replace('${hour}', '%02d' % now.hour) \
            .replace('${minute}', '%02d' % now.minute) \
            .replace('${second}', '%02d' % now.second) \
            .replace('${microsecond}', '%-06d' % now.microsecond) \
            .replace('${log_level}', '%-9s' % level.name) \
            .replace('${file_path}', last_call.filename) \
            .replace('${code_line}', str(last_call.lineno)) \
            .replace('${message}', msg)
        self.lock.acquire()
        self.queue.append((log_message, now))
        self.lock.release()

    def debug(self, msg: str):
        """debug日志"""
        if self.__log_config.log_level.value <= LogLevel.debug.value:
            self.__log(LogLevel.debug, msg)

    def info(self, msg: str):
        """通知日志"""
        if self.__log_config.log_level.value <= LogLevel.info.value:
            self.__log(LogLevel.info, msg)

    def warning(self, msg: str):
        """警告日志"""
        if self.__log_config.log_level.value <= LogLevel.warning.value:
            self.__log(LogLevel.warning, msg)

    def error(self, msg: str):
        """错误日志"""
        if self.__log_config.log_level.value <= LogLevel.error.value:
            self.__log(LogLevel.error, msg)

    def fatal(self, msg: str):
        """致命错误日志"""
        if self.__log_config.log_level.value <= LogLevel.fatal.value:
            self.__log(LogLevel.fatal, msg)

    def log(self, log_level: LogLevel = LogLevel.debug, function_introduce: str = ''):
        """日志装饰器"""
        def logging_decorator(func):
            def wrapped_function(*args, **kwargs):
                # 打印函数调用的介绍与参数
                log_message: str = '%s - args: %s, kwargs: %s' % (
                    function_introduce,
                    str(args),
                    str(kwargs)
                )
                if log_level == LogLevel.fatal:
                    self.fatal(log_message)
                elif log_level == LogLevel.error:
                    self.error(log_message)
                elif log_level == LogLevel.warning:
                    self.warning(log_message)
                elif log_level == LogLevel.info:
                    self.info(log_message)
                else:
                    self.debug(log_message)
                return func(*args, **kwargs)

            return wrapped_function

        return logging_decorator
