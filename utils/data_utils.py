# utils/data_utils.py
import re
import pandas as pd
from typing import Optional

def extract_cadastral(text: str, pattern: str) -> Optional[str]:
    """Извлечение кадастрового номера из текста"""
    if isinstance(text, str):
        match = re.search(pattern, text)
        if match:
            return match.group(0)
    return None

def safe_lower(value) -> str:
    """Безопасное преобразование в нижний регистр"""
    if pd.isna(value):
        return ''
    return str(value).lower()

def normalize_floor(value) -> Optional[int]:
    """Нормализация значения этажа"""
    if pd.isna(value):
        return None
    
    try:
        # Пытаемся преобразовать в число
        if isinstance(value, (int, float)):
            return int(value)
        
        str_value = str(value).strip().lower()
        
        # Проверяем русские числительные
        if 'первый' in str_value or '1' in str_value:
            return 1
        elif 'второй' in str_value or '2' in str_value:
            return 2
        elif 'третий' in str_value or '3' in str_value:
            return 3
        elif 'цоколь' in str_value or '-1' in str_value or 'подвал' in str_value:
            return -1
        
        # Пробуем извлечь число из строки
        numbers = re.findall(r'-?\d+', str_value)
        if numbers:
            return int(numbers[0])
            
    except (ValueError, TypeError):
        pass
    
    return None

def find_column_by_pattern(df: pd.DataFrame, patterns: list) -> Optional[str]:
    """Поиск колонки по паттернам"""
    for pattern in patterns:
        for col in df.columns:
            if pattern.lower() in col.lower():
                return col
    return None

def get_column_value(row, column_name, default=None):
    """Безопасное получение значения колонки"""
    if column_name and column_name in row:
        return row[column_name]
    return default