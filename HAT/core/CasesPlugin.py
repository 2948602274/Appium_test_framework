from HAT.core.globalContext import g_context
from HAT.parse.caseParser import case_parser

class CasesPlugin:
    def pytest_addoption(self,parser):
        parser.addoption("--type",action="store",default="yaml",help="用例类型")
        parser.addoption("--cases",action="store",help="用例路径")
        parser.addoption("--key_dir", action="store", help="扩展关键字")

    def pytest_generate_tests(self,metafunc):
        case_type=metafunc.config.getoption("type")
        cases_dir=metafunc.config.getoption("cases")
        key_dir=metafunc.config.getoption("key_dir")
        g_context().set_dict("key_dir",key_dir)

        data=case_parser(case_type,cases_dir)

        if "caseinfo" in metafunc.fixturenames:
            metafunc.parametrize("caseinfo",data["case_infos"],ids=data["case_names"])

    def pytest_collection_modifyitems(self,items):
        for item in items:
            item.name=item.name.encode("utf-8").decode("unicode_escape")
            item._nodeid=item.nodeid.encode("utf-8").decode("unicode_escape")
