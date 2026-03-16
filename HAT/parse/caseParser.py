import os.path

from HAT.parse.ExcelCaseParser import excel_case_parser
from HAT.parse.YamlCaseParser import yaml_case_parser

def case_parser(case_type,case_dir):
    config_path=os.path.join(case_dir)
    if case_type=='yaml':
        return yaml_case_parser(config_path)
    elif case_type=='excel':
        return excel_case_parser(config_path)
