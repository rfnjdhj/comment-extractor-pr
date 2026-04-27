#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import argparse
import os
import sys


class CommentExtractor:
    def __init__(self, file_path):
        self.file_path = file_path
        self.lines = []
        self.single_line_comments = []
        self.multi_line_comments = []

    def validate_file(self):
        if not os.path.exists(self.file_path):
            print(f"错误: 文件不存在 - {self.file_path}", file=sys.stderr)
            return False

        if not self.file_path.endswith('.py'):
            print(f"警告: 文件不是 .py 后缀 - {self.file_path}", file=sys.stderr)

        if os.path.getsize(self.file_path) == 0:
            print(f"提示: 文件为空 - {self.file_path}", file=sys.stderr)
            return False

        return True

    def read_file(self):
        try:
            with open(self.file_path, 'r', encoding='utf-8') as f:
                self.lines = f.readlines()
        except UnicodeDecodeError:
            try:
                with open(self.file_path, 'r', encoding='gbk') as f:
                    self.lines = f.readlines()
            except UnicodeDecodeError:
                print(f"错误: 无法解码文件，不支持的编码格式 - {self.file_path}", file=sys.stderr)
                sys.exit(1)

    def extract_comments(self):
        in_triple_double = False
        in_triple_single = False
        multi_line_start = 0
        multi_line_content = []

        for line_num, line in enumerate(self.lines, start=1):
            stripped = line.strip()
            if not in_triple_double and not in_triple_single:
                if '#' in line:
                    string_indices = self._get_string_indices(line)
                    hash_index = line.find('#')
                    while hash_index != -1:
                        in_string = False
                        for start, end in string_indices:
                            if start < hash_index < end:
                                in_string = True
                                break
                        if not in_string:
                            comment_content = line[hash_index + 1:].strip()
                            self.single_line_comments.append({
                                'line_num': line_num,
                                'content': comment_content
                            })
                            break
                        hash_index = line.find('#', hash_index + 1)

                if '"""' in stripped or "'''" in stripped:
                    triple_double_count = stripped.count('"""')
                    triple_single_count = stripped.count("'''")

                    if triple_double_count >= 2:
                        start_idx = line.find('"""')
                        end_idx = line.find('"""', start_idx + 3)
                        if start_idx != -1 and end_idx != -1:
                            content = line[start_idx + 3:end_idx].strip()
                            self.multi_line_comments.append({
                                'start_line': line_num,
                                'end_line': line_num,
                                'content': content
                            })
                    elif triple_single_count >= 2:
                        start_idx = line.find("'''")
                        end_idx = line.find("'''", start_idx + 3)
                        if start_idx != -1 and end_idx != -1:
                            content = line[start_idx + 3:end_idx].strip()
                            self.multi_line_comments.append({
                                'start_line': line_num,
                                'end_line': line_num,
                                'content': content
                            })
                    elif '"""' in stripped:
                        in_triple_double = True
                        multi_line_start = line_num
                        start_idx = line.find('"""')
                        multi_line_content = [line[start_idx + 3:].strip('\n').strip()]
                    elif "'''" in stripped:
                        in_triple_single = True
                        multi_line_start = line_num
                        start_idx = line.find("'''")
                        multi_line_content = [line[start_idx + 3:].strip('\n').strip()]
            else:
                if in_triple_double:
                    if '"""' in line:
                        end_idx = line.find('"""')
                        multi_line_content.append(line[:end_idx].strip('\n').strip())
                        in_triple_double = False
                        content = ' '.join([c for c in multi_line_content if c.strip()])
                        self.multi_line_comments.append({
                            'start_line': multi_line_start,
                            'end_line': line_num,
                            'content': content
                        })
                        multi_line_content = []
                    else:
                        multi_line_content.append(line.strip('\n').strip())
                elif in_triple_single:
                    if "'''" in line:
                        end_idx = line.find("'''")
                        multi_line_content.append(line[:end_idx].strip('\n').strip())
                        in_triple_single = False
                        content = ' '.join([c for c in multi_line_content if c.strip()])
                        self.multi_line_comments.append({
                            'start_line': multi_line_start,
                            'end_line': line_num,
                            'content': content
                        })
                        multi_line_content = []
                    else:
                        multi_line_content.append(line.strip('\n').strip())

    def _get_string_indices(self, line):
        indices = []
        in_string = False
        string_char = None
        escape_next = False
        start_idx = -1

        for i, char in enumerate(line):
            if escape_next:
                escape_next = False
                continue
            if char == '\\' and in_string:
                escape_next = True
                continue
            if char in ('"', "'"):
                if not in_string:
                    in_string = True
                    string_char = char
                    start_idx = i
                elif char == string_char:
                    in_string = False
                    indices.append((start_idx, i))
                    start_idx = -1
        return indices

    def list_comments(self):
        all_comments = []

        for comment in self.single_line_comments:
            all_comments.append({
                'line_num': comment['line_num'],
                'type': '单行注释',
                'content': comment['content']
            })

        for comment in self.multi_line_comments:
            line_info = f"{comment['start_line']}-{comment['end_line']}"
            all_comments.append({
                'line_num': comment['start_line'],
                'line_info': line_info,
                'type': '多行注释',
                'content': comment['content']
            })

        all_comments.sort(key=lambda x: x['line_num'])

        for comment in all_comments:
            line_display = comment.get('line_info', str(comment['line_num']))
            print(f"[行号 {line_display}] {comment['type']}: {comment['content']}")

    def count_comments(self):
        single_count = len(self.single_line_comments)
        multi_count = len(self.multi_line_comments)
        print(f"单行注释数量: {single_count}")
        print(f"多行注释数量: {multi_count}")
        print(f"总注释数量: {single_count + multi_count}")

    def export_comments(self):
        all_comments = []

        for comment in self.single_line_comments:
            all_comments.append({
                'line_num': comment['line_num'],
                'type': '单行注释',
                'content': comment['content']
            })

        for comment in self.multi_line_comments:
            line_info = f"{comment['start_line']}-{comment['end_line']}"
            all_comments.append({
                'line_num': comment['start_line'],
                'line_info': line_info,
                'type': '多行注释',
                'content': comment['content']
            })

        all_comments.sort(key=lambda x: x['line_num'])

        output_path = os.path.join(os.path.dirname(self.file_path), 'comments.txt')

        with open(output_path, 'w', encoding='utf-8') as f:
            for comment in all_comments:
                line_display = comment.get('line_info', str(comment['line_num']))
                f.write(f"[{line_display}] {comment['type']}: {comment['content']}\n")

        print(f"注释已导出到: {output_path}")


def main():
    parser = argparse.ArgumentParser(description='Python 代码注释提取工具')
    subparsers = parser.add_subparsers(dest='command', help='可用子命令')

    list_parser = subparsers.add_parser('list', help='列出所有注释')
    list_parser.add_argument('file_path', help='Python 文件路径')

    count_parser = subparsers.add_parser('count', help='统计注释数量')
    count_parser.add_argument('file_path', help='Python 文件路径')

    export_parser = subparsers.add_parser('export', help='导出注释到文件')
    export_parser.add_argument('file_path', help='Python 文件路径')

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    extractor = CommentExtractor(args.file_path)

    if not extractor.validate_file():
        sys.exit(1)

    extractor.read_file()
    extractor.extract_comments()

    if args.command == 'list':
        extractor.list_comments()
    elif args.command == 'count':
        extractor.count_comments()
    elif args.command == 'export':
        extractor.export_comments()


if __name__ == '__main__':
    main()
