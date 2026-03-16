import ast
import json
import os.path
import re
import uuid

import pandas as pd

from HAT.core.globalContext import g_context


def load_dbinfo(all_sheets):
    db_config=all_sheets.fillna("").to_dict(orient="records")

    config_dict={}
    for item in db_config:
        db_info={}
        db_name=item.get('别名')
        host=item.get('服务器IP')
        port=item.get('端口号')
        user=item.get('用户名')
        password=item.get('密码')
        db=item.get('数据库名称')

        db_info.update({"host":host})
        db_info.update({"port":port})
        db_info.update({"user":user})
        db_info.update({"password":password})
        db_info.update({"db":db})

        config_dict[db_name]=db_info
    return config_dict

def load_browserInfo(all_sheets):
    config_dict={}
    br_config=all_sheets.fillna("").to_dict(orient="records")
    for item in br_config:
        browser_data={"capability":{"browserName":item.get("浏览器名称")}}
        gird_url=item.get("Grid服务器地址(二选一)")
        driver_path=item.get("本地驱动地址(二选一)")
        capability=item.get("启动参数")

        if gird_url!="":
            browser_data["grid_url"]=gird_url
        if driver_path!="":
            browser_data["driver_path"]=driver_path
        browser_data["capability"].update(json.loads(capability))
    config_dict.update(browser_data)
    return config_dict

def load_web_ele(all_sheets):
    web_ele=all_sheets.to_dict(orient="records")
    config_dict={
        item["元素名称"]:{
            "定位方式":item["定位方式"],
            "目标对象":item["目标对象"]
        }
        for item in web_ele
    }
    return config_dict

def load_configuration(all_sheets):
    config_dict={row['配置名']:row["配置值"]  for _,row in all_sheets.iterrows()}

    for key,value in config_dict.items():
        config_dict[key]=to_dict(value)
    return config_dict

def to_dict(value):
    if isinstance(value, dict):
        return value
    elif isinstance(value, str):
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            return value
    else:
        return value

def load_context_from_excel(folder_path):
    excel_file_path=os.path.join(folder_path, 'context.xlsx')

    context_data={}

    all_sheets=pd.read_excel(excel_file_path,sheet_name="数据库配置")
    config_dict=load_dbinfo(all_sheets)
    context_data.update({"_数据库":config_dict})

    all_sheets = pd.read_excel(excel_file_path, sheet_name="浏览器配置")
    config_dict=load_browserInfo(all_sheets)
    context_data.update({"_浏览器":config_dict})

    all_sheets = pd.read_excel(excel_file_path, sheet_name="WEB页面元素")
    config_dict = load_web_ele(all_sheets)
    context_data.update({"_WEB页面元素": config_dict})

    all_sheets = pd.read_excel(excel_file_path, sheet_name="通用配置")
    config_dict = load_configuration(all_sheets)
    context_data.update(config_dict)

    if context_data:g_context().set_by_dict(context_data)

def group_cases_by_title(data):
    current_case=None
    result=[]
    for row in data:
        module_1=row.get('模块')
        module_2=row.get('功能')
        title=row.get('用例标题')
        case_type=row.get('用例类型')
        if case_type is None:
            case_type=g_context().get_dict('用例类型')
        step_desc=row.get("测试步骤")
        action_type=row.get("操作类型")
        data_content=row.get("数据内容")

        data_content_dict={}
        if data_content is not None and data_content!="":
            pattern = r'(\w+)=(?:"([^"]*)"|(\S+))'
            matches = re.findall(pattern, data_content)
            for key, quoted_value, unquoted_value in matches:
                value = quoted_value if quoted_value else unquoted_value
                if value is not None:
                    data_content_dict[key]=safe_convert_value(value)
                else:
                    data_content_dict[key] = None

        if title is not None and title!="":
            if current_case is not None:
                result.append(current_case)

            current_case={"基础配置":{},"用例步骤":[]}
            current_case["基础配置"].update({"用例标题":title})
            current_case["基础配置"].update({"用例类型":case_type})
            current_case["基础配置"].update({"一级模块":module_1})
            current_case["基础配置"].update({"二级模块":module_2})

        if current_case is not None:
            current_case["用例步骤"].append({
                step_desc:{
                    "操作类型":action_type,
                    **data_content_dict
                }
            })

    if current_case is not None:
        result.append(current_case)
    return result

def safe_convert_value( value_str):
    value_str = value_str.strip()

    try:
        return json.loads(value_str)
    except json.JSONDecodeError:
        pass
    try:
        return ast.literal_eval(value_str)
    except (SyntaxError, ValueError):
        return value_str

def load_excel_files(config_path):
    excel_caseInfos = []
    suite_folder = os.path.join(config_path)
    load_context_from_excel(suite_folder)
    file_names = [(int(f.split("_")[0]), f) for f in os.listdir(suite_folder) if
                  f.endswith('.xlsx') and f.split('_')[0].isdigit()]
    file_names.sort()
    file_names = [f[-1] for f in file_names]

    for file_name in file_names:
        file_path = os.path.join(suite_folder, file_name)
        data=pd.read_excel(file_path, sheet_name=0)
        data=data.where(data.notnull(),None)
        data=data.to_dict(orient="records")
        grop_cases=group_cases_by_title(data)
        for case in grop_cases:
            excel_caseInfos.append(case)
    return excel_caseInfos

def excel_case_parser(config_path):
    case_infos=[]
    case_names=[]
    excel_caseInfos=load_excel_files(config_path)
    for caseinfo in excel_caseInfos:
        case_name=caseinfo.get("基础配置").get("用例标题", uuid.uuid4().__str__())
        case_infos.append(caseinfo)
        case_names.append(case_name)
    return {
        "case_infos": case_infos,
        "case_names": case_names
    }
