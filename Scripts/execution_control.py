"""Optional cooperative foreground boundary; existing CLI behavior is unchanged."""
from contextlib import contextmanager
from contextvars import ContextVar
import time

_control=ContextVar('jbp_foreground_control',default=None)


class ExecutionStopped(BaseException):pass


def check():
    control=_control.get()
    if control is not None and control.is_set():raise ExecutionStopped()


def sleep(seconds):
    control=_control.get()
    if control is None:return time.sleep(seconds)
    if control.wait(max(0,seconds)):raise ExecutionStopped()


@contextmanager
def scope(control):
    token=_control.set(control)
    try:yield
    finally:_control.reset(token)
