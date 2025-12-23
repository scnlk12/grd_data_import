from threading import Thread

__all__ = [
    "async_function"
]


def async_function(f):
    """多线程装饰器"""

    def wrapper(*args, **kwargs):
        thr = Thread(target=f, args=args, kwargs=kwargs)
        thr.start()

    return wrapper
