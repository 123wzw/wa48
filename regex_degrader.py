import re


class RegexDegrader:
    @staticmethod
    def degrade(regex_pattern):
        degraded = regex_pattern
        
        degraded = RegexDegrader._remove_nested_quantifiers(degraded)
        degraded = RegexDegrader._simplify_alternations(degraded)
        degraded = RegexDegrader._remove_lookarounds(degraded)
        degraded = RegexDegrader._simplify_groups(degraded)
        
        if degraded != regex_pattern:
            try:
                re.compile(degraded)
                return degraded, True
            except re.error:
                pass
        
        return regex_pattern, False
    
    @staticmethod
    def _remove_nested_quantifiers(pattern):
        quantifiers = ['+', '*', '?']
        
        def find_matching_paren(s, start):
            depth = 0
            for i in range(start, len(s)):
                if s[i] == '(' and (i == 0 or s[i-1] != '\\'):
                    depth += 1
                elif s[i] == ')' and (i == 0 or s[i-1] != '\\'):
                    depth -= 1
                    if depth == 0:
                        return i
            return -1
        
        def has_quantifier_inside(s):
            i = 0
            while i < len(s):
                if s[i] in quantifiers and (i == 0 or s[i-1] != '\\'):
                    return True
                if s[i] == '{' and (i == 0 or s[i-1] != '\\'):
                    end_brace = s.find('}', i)
                    if end_brace != -1:
                        return True
                i += 1
            return False
        
        result = []
        i = 0
        while i < len(pattern):
            if pattern[i] == '(' and (i == 0 or pattern[i-1] != '\\'):
                group_start = i
                group_end = find_matching_paren(pattern, i)
                if group_end == -1:
                    result.append(pattern[i:])
                    break
                
                group_inner = pattern[group_start+1:group_end]
                group_content = pattern[group_start:group_end+1]
                
                after_group = group_end + 1
                outer_quant = ''
                
                if after_group < len(pattern):
                    if pattern[after_group] in quantifiers:
                        outer_quant = pattern[after_group]
                        after_group += 1
                    elif pattern[after_group] == '{':
                        end_brace = pattern.find('}', after_group)
                        if end_brace != -1:
                            outer_quant = pattern[after_group:end_brace+1]
                            after_group = end_brace + 1
                
                if outer_quant and has_quantifier_inside(group_inner):
                    simplified = '(' + RegexDegrader._remove_nested_quantifiers(group_inner) + ')'
                    result.append(simplified)
                    i = after_group
                else:
                    result.append(group_content)
                    i = group_end + 1
            else:
                result.append(pattern[i])
                i += 1
        
        return ''.join(result)
    
    @staticmethod
    def _simplify_alternations(pattern):
        result = []
        i = 0
        depth = 0
        group_start = -1
        
        while i < len(pattern):
            c = pattern[i]
            
            if c == '(' and (i == 0 or pattern[i-1] != '\\'):
                if depth == 0:
                    group_start = i
                depth += 1
            elif c == ')' and (i == 0 or pattern[i-1] != '\\'):
                depth -= 1
                if depth == 0 and group_start >= 0:
                    group_content = pattern[group_start+1:i]
                    if '|' in group_content:
                        parts = group_content.split('|')
                        parts = [p.strip() for p in parts if p.strip()]
                        if len(parts) > 2:
                            simplified = '|'.join(parts[:2])
                            result.append('(' + simplified + ')')
                        else:
                            result.append(pattern[group_start:i+1])
                    else:
                        result.append(pattern[group_start:i+1])
                    group_start = -1
                    i += 1
                    continue
            
            if depth == 0 and group_start < 0:
                result.append(c)
            
            i += 1
        
        if group_start >= 0:
            result.append(pattern[group_start:])
        
        return ''.join(result)
    
    @staticmethod
    def _remove_lookarounds(pattern):
        pattern = re.sub(r'\(\?=[^)]*\)', '', pattern)
        pattern = re.sub(r'\(\?![^)]*\)', '', pattern)
        pattern = re.sub(r'\(\?<=[^)]*\)', '', pattern)
        pattern = re.sub(r'\(\?<![^)]*\)', '', pattern)
        return pattern
    
    @staticmethod
    def _simplify_groups(pattern):
        result = []
        i = 0
        while i < len(pattern):
            if i + 2 < len(pattern) and pattern[i:i+2] == '(?':
                j = i + 2
                depth = 1
                while j < len(pattern) and depth > 0:
                    if pattern[j] == '(' and (j == 0 or pattern[j-1] != '\\'):
                        depth += 1
                    elif pattern[j] == ')' and (j == 0 or pattern[j-1] != '\\'):
                        depth -= 1
                    j += 1
                if depth == 0:
                    i = j
                    continue
            
            if i < len(pattern):
                result.append(pattern[i])
            i += 1
        
        return ''.join(result)


def degrade_regex(regex_pattern):
    return RegexDegrader.degrade(regex_pattern)
