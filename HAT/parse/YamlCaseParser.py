import copy
import os.path
import uuid
from shutil import Error

import yaml

from HAT.core.globalContext import g_context


def read_yaml(file_path):
    case_infos=[]
    with open(file_path,'r', encoding='utf-8') as f:
        data=yaml.load(f,Loader=yaml.FullLoader)
    case_infos.append(data)
    return case_infos

def load_context_from_yaml(folder_path):
    try:
        yaml_file_path=os.path.join(folder_path,'context.yaml')
        with open(yaml_file_path,'r', encoding='utf-8') as f:
            data=yaml.load(f,Loader=yaml.FullLoader)
            if data:g_context().set_by_dict(data)
    except Exception as e:
        raise Error('读取context.yaml文件数据失败',e)

def load_yaml_files(config_path):
    yaml_caseInfos=[]
    suite_folder=os.path.join(config_path)
    load_context_from_yaml(suite_folder)
    file_names=[(int(f.split("_")[0]), f)  for f in os.listdir(suite_folder) if f.endswith('.yaml') and f.split('_')[0].isdigit()]
    file_names.sort()
    file_names=[f[-1] for f in file_names]

    for file_name in file_names:
        file_path=os.path.join(suite_folder,file_name)
        with open(file_path,'r', encoding='utf-8') as rfile:
            data=yaml.load(rfile,Loader=yaml.FullLoader)
            yaml_caseInfos.append(data)
    return yaml_caseInfos


def yaml_case_parser(config_path):
    case_infos=[]
    case_names=[]
    yaml_caseInfos=load_yaml_files(config_path)

    for case_info in yaml_caseInfos:
        ddts=case_info.get("数据驱动",[])

        if len(ddts)>0:
            case_info.pop("数据驱动")

        if len(ddts)==0:
            case_name=case_info.get("基础配置").get("用例标题", uuid.uuid4().__str__())
            case_names.append(case_name)
            case_infos.append(case_info)

        else:
            for ddt in ddts:
                new_case=copy.deepcopy(case_info)
                new_case.update({"local_context":ddt})
                case_name = case_info.get("基础配置").get("用例标题", uuid.uuid4().__str__())
                case_name = f'{case_name}-{ddt.get("描述标题", uuid.uuid4().__str__())}'
                new_case.get("基础配置").update({"用例标题": case_name})
                case_names.append(case_name)
                case_infos.append(new_case)

    return {
        "case_infos":case_infos,
        "case_names":case_names
    }
