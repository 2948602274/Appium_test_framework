import argparse
import os
import shutil
import subprocess
import sys
import time

import pytest
from _pytest.config import ExitCode
from loguru import logger

from HAT.core.CasesPlugin import CasesPlugin
from HAT.extend.allure_combine.combine import combine_allure

if not os.path.exists("logs"):
    os.mkdir("logs")

log_level = os.getenv("HAT_LOG_LEVEL", "INFO").upper()
time_str = time.strftime("%Y_%m_%d_%H_%M_%S", time.localtime())
logger.configure(
    handlers=[
        {"sink": sys.stdout, "level": "WARNING"},
        {"sink": os.path.join("./logs", f"hat_{time_str}.log"), "level": log_level},
    ]
)


def parse_args():
    """进行参数解析。"""
    parser = argparse.ArgumentParser(description="华测教育(vip.hctestedu.com) 多端融合自动化测试工具。\n【从0教你如何开发及拓展，快速提升实力！】")
    parser.add_argument('--version', action="version", version="v202507.1")
    parser.add_argument('--type', type=str, default='yaml', help='测试用例类型: yaml | excel', required=False)
    parser.add_argument('--cases', type=str, help='指定测试用例的文件夹路径.', required=True)
    parser.add_argument('--keyDir', type=str, help='拓展关键字代码文件夹路径.', required=False)
    parser.add_argument('--alluredir', type=str,default=os.path.join(os.getcwd(),"test-results"), help='文件夹路径，用于保存测试执行后的结果数据.', required=False)
    parser.add_argument('--report_html_path', type=str,default=os.path.join(os.getcwd(),"HTML测试报告"), help='HTML测试报告的保存位置.', required=False)
    return parser.parse_args()


cmd_args = parse_args()


def run():
    print(f"###############################################")
    print(f"######## 华测教育科技（http://vip.hctestedu.com）   ")
    print(f"######## 自研多端融合自动化测试工具(版本v202507.1)      ")
    print(f"######## 四合一：WEB/接口/APP/AI自动化      ")
    print(f"######## 提升软件测试能力！认准(华测)全栈测试专家  ")
    print(f"################################################")

    pytest_args = ["-v", "--no-header", "-s", "--clean-alluredir", "-W", "ignore"]
    if cmd_args.type:
        pytest_args.append(f"--type={cmd_args.type}")
    if cmd_args.cases:
        pytest_args.append(f"--cases={cmd_args.cases}")
    if cmd_args.keyDir:
        pytest_args.append(f"--keyDir={cmd_args.keyDir}")
    if cmd_args.alluredir:
        pytest_args.append(f"--alluredir={cmd_args.alluredir}")

    import HAT.core.TestRunner as TestRunner
    pytest_args.append(TestRunner.__file__)

    logger.info(f"########开始环境检查#######")
    logger.info(f"1. 检查allure-pytest是否存在")
    from allure_pytest import plugin as allure_plugin
    logger.info(f"allure-pytest加载成功{allure_plugin}")

    logger.info(f"2. 检查当前环境中是否存在 allure 工具")
    if shutil.which("allure") is not None:
        logger.info(f"allure 检查通过")
    else:
        logger.error(f"请确保您的计算机中已安装 allure，并配置环境变量")
        sys.exit(1)

    exit_code = pytest.main(pytest_args, plugins=[CasesPlugin()])
    print("测试结束，开始生成测试报告...")

    if ExitCode.OK == exit_code or ExitCode.TESTS_FAILED == exit_code:
        try:
            subprocess.check_output(f"allure generate --lang zh {cmd_args.alluredir}  -c -o {cmd_args.report_html_path}",
                                    shell=True, universal_newlines=True)
            combine_allure(cmd_args.report_html_path)
            import webbrowser
            webbrowser.open(os.path.join(cmd_args.report_html_path, "report.html"))
        except subprocess.CalledProcessError as e:
            logger.exception(e)
            logger.error(f"测试报告出现问题！{e}")
    else:
        if ExitCode.NO_TESTS_COLLECTED == exit_code:
            logger.error("没有发现任何测试用例！")
        else:
            logger.error("测试用例执行失败！")
    print(f"##################### 执行结束 ##########################")


if __name__ == '__main__':
    run()
