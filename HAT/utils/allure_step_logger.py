import contextvars
import io
from contextlib import contextmanager

import allure
from loguru import logger


class StepLogCollector:
    def __init__(self):
        self.log_buffer=io.StringIO()
        self.sink_id=None

    def __enter__(self):
        self.sink_id=logger.add(self.log_buffer,level='DEBUG')
        return self

    def __exit__(self,exc_type,exc_val,exc_tb):
        logger.remove(self.sink_id)
        log_content=self.log_buffer.getvalue()
        if log_content.strip():
            allure.attach(
                log_content,
                name='日志内容',
                attachment_type=allure.attachment_type.TEXT
            )
        self.log_buffer.close()


_current_step_name = contextvars.ContextVar("current_step_name", default=None)


@contextmanager
def allure_step_with_log(step_name):
    token=_current_step_name.set(step_name)
    with allure.step(step_name):
        with StepLogCollector() as collector:
            yield collector
    _current_step_name.reset(token)
