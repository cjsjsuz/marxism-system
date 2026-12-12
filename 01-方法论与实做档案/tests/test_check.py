#!/usr/bin/env python3
"""隔离测试 check.sh 的失败报告，不访问或修改真实 /skills、文献和快照。
用法：python3 test_check.py NEW_CHECK_SH [OLD_CHECK_SH]
复制脚本，仅将其 /skills/ 路径换成夹具内目录；其余检查逻辑保持原样。
"""
from pathlib import Path
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile


def put(root, name, value):
    p = root / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(value, encoding='utf-8')
    return p


def fixture(root, script):
    skills = root / 'fixture-skills'
    put(root, 'check.sh', script.read_text().replace('/skills/', str(skills) + '/'))
    put(root, '00-导读.md', '# 导读\n')
    put(root, '05-计划.md', '# 计划\n')
    method = '01-方法论与实做档案'
    put(root, method + '/METHOD.md', '研究程序\n')
    put(root, method + '/README.md', '| 编号 | 对象 |\n| R01 | [记录](runs/R01-例.md) |\n')
    put(root, method + '/runs/R01-例.md', '测试记录\n')
    put(root, method + '/runs/R05-限枪与百亿/00-评估.md', '兼容旧检查入口\n')
    put(root, method + '/CHANGELOG.md', '# 变更\n')
    put(root, method + '/记忆钩子.md', '加载METHOD\n')
    put(root, method + '/mirror.sh', 'exit 0\n')
    for version in ['v5.2', '2026-11-07-逐条重构前']:
        p = put(root, method + '/snapshots/' + version + '/原文.md', '快照\n')
        put(p.parent, 'SHA256SUMS', hashlib.sha256(p.read_bytes()).hexdigest() + '  原文.md\n')
    for directory in ['原著', '二手', '原件', '提取']:
        (root / '03-原始文献' / directory).mkdir(parents=True, exist_ok=True)
    put(root, '03-原始文献/原著/样本.txt', '样本')
    put(root, '03-原始文献/二手/测试研究.md', '研究材料')
    put(root, '03-原始文献/00-文献总目.md',
        '| 原著文件 | 1 件 |\n| 原著汉字 | **2** |\n| 二手读物 | 1 件 |\n'
        '| 原件（epub/pdf） | 0 件 |\n| 提取层 | 0 件 |\n测试研究\n')
    for rel in ['SKILL.md', 'references/specimens.md']:
        put(root, '06-文风工具-列宁毛式/' + rel, '文风样本\n')
        put(skills, 'lenin-mao-voice/' + rel, '文风样本\n')
    return skills


def mutate(root, scenario):
    if scenario == 'catalog_invalid_utf8':
        (root / '03-原始文献/00-文献总目.md').write_bytes(b'\xff')
    elif scenario == 'original_invalid_utf8':
        (root / '03-原始文献/原著/样本.txt').write_bytes('样本'.encode() + b'\xff')
    elif scenario == 'missing_inventory_directory':
        (root / '03-原始文献/提取').rmdir()
    elif scenario == 'empty_run_table':
        (root / '01-方法论与实做档案/README.md').write_text('| 编号 | 对象 |\n')
    elif scenario == 'missing_run_link':
        (root / '01-方法论与实做档案/README.md').write_text('| R01 | [记录](runs/R01-不存在.md) |\n')
    elif scenario == 'newer_snapshot_changed':
        (root / '01-方法论与实做档案/snapshots/2026-11-07-逐条重构前/原文.md').write_text('被改写的快照\n')


def main():
    scripts = [Path(arg).resolve() for arg in sys.argv[1:]]
    if not scripts:
        raise SystemExit('提供待测check.sh路径')
    scenarios = ['healthy', 'catalog_invalid_utf8', 'original_invalid_utf8',
                 'missing_inventory_directory', 'empty_run_table', 'missing_run_link',
                 'newer_snapshot_changed']
    results = []
    for script_index, script in enumerate(scripts):
        for scenario in scenarios:
            with tempfile.TemporaryDirectory(prefix='method-check-test-') as directory:
                root = Path(directory)
                skills = fixture(root, script)
                mutate(root, scenario)
                shutil.copytree(root / '01-方法论与实做档案', skills / 'methodology')
                run = subprocess.run(['bash', str(root / 'check.sh')], capture_output=True, text=True, timeout=30)
                expected_failure = scenario != 'healthy'
                passed = (run.returncode != 0) == expected_failure
                result = {'version': 'current' if script_index == 0 else 'before',
                          'scenario': scenario, 'exit_code': run.returncode,
                          'expected_failure': expected_failure, 'expectation_met': passed}
                if not passed and script_index == 0:
                    result.update(stdout=run.stdout, stderr=run.stderr)
                results.append(result)
    print(json.dumps(results, ensure_ascii=False, indent=2))
    raise SystemExit(0 if all(r['expectation_met'] for r in results if r['version'] == 'current') else 1)


if __name__ == '__main__':
    main()
