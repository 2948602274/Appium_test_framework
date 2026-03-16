import copy

import allure
from tqdm import tqdm

from HAT.context.WebCaseContext import WebCaseContext
from HAT.core.globalContext import g_context
from HAT.extend.script import run_script
from HAT.utils.VarRender import refresh
from HAT.utils.allure_step_logger import allure_step_with_log


class TestRunner:
    def test_case_execute(self, caseinfo):
        case_context = None
        try:
            base_info = caseinfo.get("基础配置", {})
            case_type = base_info.get("用例类型")
            if case_type == "WebCase":
                case_context = WebCaseContext()
                keywords = case_context.init_keywords()
            else:
                raise ValueError(f"不支持的用例类型: {case_type}")

            allure.dynamic.parameter("caseinfo", "")
            allure.dynamic.feature(base_info.get("一级模块", "默认模块"))
            allure.dynamic.story(base_info.get("二级模块", "默认模块"))
            allure.dynamic.title(base_info.get("用例标题", "默认模块"))

            local_context = caseinfo.get("local_context", {})
            context = copy.deepcopy(g_context().show_dict())
            context.update(local_context)

            pre_script = refresh(caseinfo.get("前置脚本"), context)
            if pre_script:
                for script in eval(pre_script):
                    run_script.exec_script(script, g_context().show_dict())

            steps = caseinfo.get("用例步骤", [])
            with tqdm(total=len(steps), desc="开始执行") as pbar:
                for step in steps:
                    step_name = list(step.keys())[0]
                    step_value = list(step.values())[0]
                    print(step_name, step_value)
                    pbar.set_description(f'{base_info.get("用例标题")}-当前步骤:{step_name}')
                    pbar.update(1)

                    context = copy.deepcopy(g_context().show_dict())
                    context.update(local_context)
                    step_value = eval(refresh(step_value, context))
                    print("渲染之后的用例数据,没有模板", step_value)

                    with allure_step_with_log(step_name):
                        key = step_value["操作类型"]
                        try:
                            key_func = keywords.__getattribute__(key)
                            key_func(**step_value)
                        except AttributeError:
                            if g_context().get_dict("key_dir") is not None:
                                keywords.ex_invoke(key=key, step_value=step_value)
                        except Exception as e:
                            print("执行用例报错了", e)
                            raise

            context = copy.deepcopy(g_context().show_dict())
            context.update(local_context)
            post_script = refresh(caseinfo.get("后置脚本"), context)
            if post_script:
                for script in eval(post_script):
                    run_script.exec_script(script, g_context().show_dict())
        finally:
            if case_context is not None:
                case_context.release()
