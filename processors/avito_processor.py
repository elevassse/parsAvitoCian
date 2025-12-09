# processors/avito_processor.py (исправленная версия)
import pandas as pd
import numpy as np
from typing import Dict, Optional, Any
from .base_processor import BaseDataProcessor
from utils.data_utils import extract_cadastral, safe_lower, normalize_floor
import re
import config
from datetime import datetime

class AvitoProcessor(BaseDataProcessor):
    """Обработчик данных Авито"""
    
    def __init__(self, config_dict: Dict):
        super().__init__(config_dict)
        self.source_name = "Авито"
    
    def load_data(self, file_path: str, sheet_name: Optional[str] = None) -> pd.DataFrame:
        """Загрузка данных Авито"""
        try:
            xl = pd.ExcelFile(file_path)
            
            # Ищем лист с Авито
            avito_sheets = [sheet for sheet in xl.sheet_names 
                          if config.FILE_CONFIG['avito_sheet_pattern'].lower() in sheet.lower()]
            
            if not avito_sheets:
                return pd.DataFrame()
            
            sheet_name = avito_sheets[0]
            
            # Загружаем данные с первой строки как заголовок
            df = pd.read_excel(file_path, sheet_name=sheet_name, header=0)
            
            # Убираем пустые строки
            df = df.dropna(how='all')
            
            # Преобразуем заголовки в строки
            df.columns = df.columns.astype(str)
            
            return df
            
        except Exception as e:
            return pd.DataFrame()
    
    def extract_cadastral(self, row: pd.Series) -> Optional[str]:
        """Извлечение кадастрового номера для Авито"""
        # Проверяем описание
        description = row.get('item.description', '')
        if pd.notna(description):
            cadastral = extract_cadastral(str(description), config.PROCESSING_CONFIG['cadastral_pattern'])
            if cadastral:
                return cadastral
        
        # Проверяем описание в HTML формате
        description_html = row.get('item.descriptionHtml', '')
        if pd.notna(description_html):
            cadastral = extract_cadastral(str(description_html), config.PROCESSING_CONFIG['cadastral_pattern'])
            if cadastral:
                return cadastral
        
        # Проверяем заголовок
        title = row.get('item.title', '')
        if pd.notna(title):
            cadastral = extract_cadastral(str(title), config.PROCESSING_CONFIG['cadastral_pattern'])
            if cadastral:
                return cadastral
        
        return None
    
    def determine_type(self, row: pd.Series) -> str:
        """Определение типа помещения для Авито"""
        # Получаем заголовок - основной источник информации
        title = safe_lower(str(row.get('item.title', '')))
        
        # Получаем описание для дополнительной информации
        description = safe_lower(str(row.get('item.description', '')))
        
        # Получаем параметры
        params = safe_lower(str(row.get('paramsBlock.title', '')))
        
        # Получаем категорию
        category = safe_lower(row.get('item.category.parent.slug', ''))
        
        # Объединяем все тексты для анализа
        all_texts = f"{title} {description} {params} {category}"
        
        # Определяем тип по ключевым словам с приоритетом
        type_patterns = [
            # Торговые помещения
            {'patterns': ['торговое помещение', 'торговое', 'торговая площадь'], 'type': 'торговое'},
            {'patterns': ['магазин', 'shop', 'shopp'], 'type': 'магазин'},
            
            # Общепит
            {'patterns': ['кафе', 'ресторан', 'общепит', 'cafe', 'restaurant'], 'type': 'общепит'},
            
            # Свободного назначения
            {'patterns': ['свободного назначения', 'свободного', 'freeappointment', 'free purpose'], 'type': 'свободного назначения'},
            
            # Офисы
            {'patterns': ['офис', 'office'], 'type': 'офис'},
            
            # Склады
            {'patterns': ['склад', 'складское', 'warehouse', 'storage'], 'type': 'склад'},
            
            # Здания
            {'patterns': ['здание', 'building'], 'type': 'здание'},
            
            # Готовый бизнес
            {'patterns': ['готовый бизнес', 'бизнес под ключ', 'действующий бизнес'], 'type': 'готовый бизнес'},
        ]
        
        for pattern_group in type_patterns:
            for pattern in pattern_group['patterns']:
                if pattern in title or pattern in description or pattern in params or pattern in category:
                    return pattern_group['type']
        
        # Если не нашли, используем категорию из Авито
        if 'trading' in category or 'retail' in category:
            return 'торговое'
        elif 'freeappointment' in category:
            return 'свободного назначения'
        elif 'office' in category:
            return 'офис'
        elif 'warehouse' in category or 'storage' in category:
            return 'склад'
        
        return 'неизвестно'
    
    def find_columns(self, df: pd.DataFrame) -> Dict[str, str]:
        """Поиск необходимых колонок в данных Авито"""
        columns_found = {}
        
        # 1. КАТЕГОРИЯ - используем заголовок объявления
        category_col = None
        priority_order = ['item.title', 'paramsBlock.title', 'item.description', 'item.category.parent.slug']
        
        for col_name in priority_order:
            if col_name in df.columns:
                category_col = col_name
                break
        
        if not category_col:
            for col in df.columns:
                col_lower = col.lower()
                if 'title' in col_lower and 'item' in col_lower:
                    category_col = col
                    break
        
        if not category_col and 'item.title' in df.columns:
            category_col = 'item.title'
        
        # 2. ЭТАЖ
        floor_col = None
        for col in df.columns:
            if 'этаж' in col.lower() and col.lower() == 'этаж':
                floor_col = col
                break
        
        # 3. ТИП ЗДАНИЯ
        building_type_col = None
        for col in df.columns:
            if 'тип.здания' in col.lower():
                building_type_col = col
                break
        
        # 4. ССЫЛКА - исправлено
        url_col = None
        for col in df.columns:
            if col.lower() == 'ссылка':
                url_col = col
                break
        
        # Если не нашли точное совпадение, ищем похожие
        if not url_col:
            for col in df.columns:
                if 'ссылка' in col.lower():
                    url_col = col
                    break
        
        # Возвращаем найденные колонки
        return {
            'category': category_col or 'item.title',
            'floor': floor_col or 'Этаж',
            'building_type': building_type_col or 'Тип.здания',
            'description': 'item.description',
            'address': 'item.address',
            'url': url_col or 'Ссылка',  # Используем колонку "Ссылка"
            'price': 'item.price',
            'area': 'Общая.площадь',
        }
    
    def map_columns(self) -> Dict[str, Any]:
        """Маппинг колонок Авито к общему формату"""
        return {
            'долгота': {'column': 'item.geo.coords.lng', 'default': None},
            'широта': {'column': 'item.geo.coords.lat', 'default': None},
            'адрес': {'column': 'item.address', 'default': None},
            'ссылка': {'column': 'Ссылка', 'default': None},  # Используем колонку "Ссылка"
            'id': {'column': 'item.id', 'default': None},
            'дата публикации объявления': {'column': 'item.sortFormatedDate', 'default': None},
            'дата редактирования объявления': {'column': 'item.finishTime', 'default': None},
            'дата скачивания в файл': {'column': 'Загружено', 'default': config.PROCESSING_CONFIG['default_download_date']},
            'описание': {'column': 'item.description', 'default': ''},
            'кадастровый номер': {'type': 'calculated', 'field': 'Кадастровый номер'},
            'общая площадь': {'column': 'Общая.площадь', 'default': None},
            'торговая площадь': {'type': 'calculated', 'field': 'торговая площадь'},
            'тип': {'type': 'calculated', 'field': 'Тип помещения'},
            'класс': {'column': 'Класс.здания', 'default': None},
            'назначение': {'column': 'item.category.parent.slug', 'default': None},
            'состояние': {'column': 'Отделка', 'default': None},
            'планировка': {'column': 'Планировка', 'default': None},
            'мощность электричества': {'column': 'Мощность.электросети', 'default': None},
            'вход': {'column': 'Отдельный.вход', 'default': None},
            'витринные окна': {'column': 'item.hasShopWindows', 'default': None},
            'этаж': {'column': 'Этаж', 'default': None},
            'всего этажей в здании': {'column': 'item.building.floorsCount', 'default': None},
            'тип здания': {'column': 'Тип.здания', 'default': None},
            'название здания': {'column': 'item.building.name', 'default': None},
            'материал стен': {'column': 'item.building.material', 'default': None},
            'парковка': {'column': 'Парковка', 'default': None},
            'цена всего': {'column': 'item.price', 'default': None},
            'цена за 1 м2': {'column': 'item.formattedPrice.rubPricePostfix', 'default': None},
            'НДС': {'column': 'item.vat', 'default': None},
            'высота потолка': {'column': 'Высота.потолков', 'default': None},
            'тип отопления': {'column': 'Отопление', 'default': None},
        }
    
    def apply_complex_mapping(self, df: pd.DataFrame, mapping_info: Dict) -> pd.Series:
        """Применение сложного маппинга для Авито"""
        if 'type' in mapping_info and mapping_info['type'] == 'calculated':
            return pd.Series([None] * len(df))
        
        if 'column' in mapping_info:
            column_name = mapping_info['column']
            default_value = mapping_info.get('default')
            
            if column_name in df.columns:
                value = df[column_name]
                
                # Особый обработка для ссылки
                if column_name == 'Ссылка' and value is not None:
                    return self._process_url(value)
                
                # Особый обработка для даты редактирования
                if column_name == 'item.finishTime' and value is not None:
                    return self._process_finish_time(value)
                
                # Особый обработка для даты публикации
                if column_name == 'item.sortFormatedDate' and value is not None:
                    return self._process_date(value)
                
                return value
            else:
                # Ищем похожие колонки
                for col in df.columns:
                    col_lower = col.lower()
                    column_name_lower = column_name.lower()
                    
                    # Для ссылки ищем любую колонку с "ссылка"
                    if column_name_lower == 'ссылка' and 'ссылка' in col_lower:
                        value = df[col]
                        return self._process_url(value)
                    
                    # Для других колонок ищем частичное совпадение
                    if column_name_lower in col_lower or col_lower in column_name_lower:
                        value = df[col]
                        
                        # Особый обработка для даты редактирования
                        if 'finishtime' in col_lower and value is not None:
                            return self._process_finish_time(value)
                        
                        # Особый обработка для даты публикации
                        if 'sortformateddate' in col_lower and value is not None:
                            return self._process_date(value)
                        
                        return value
                
                return pd.Series([default_value] * len(df))
        
        return pd.Series([None] * len(df))
    
    def _process_url(self, url_series: pd.Series) -> pd.Series:
        """Обработка URL-адресов объявлений"""
        def format_url(url):
            if pd.isna(url):
                return None
            
            url_str = str(url).strip()
            
            # Если URL уже полный (начинается с http)
            if url_str.startswith(('http://', 'https://')):
                return url_str
            
            # Если URL относительный, добавляем базовый домен Авито
            if url_str.startswith('/'):
                return f"https://www.avito.ru{url_str}"
            
            # Если это просто ID или путь, создаем полный URL
            if url_str.isdigit():  # ID объявления
                return f"https://www.avito.ru/saratov/kommercheskaya_nedvizhimost/_{url_str}"
            
            # Если это путь без слеша в начале
            if 'avito.ru' not in url_str and '/' in url_str:
                return f"https://www.avito.ru/{url_str}"
            
            # Если это какой-то другой текст, возвращаем как есть
            return url_str
        
        return url_series.apply(format_url)
    
    def _process_finish_time(self, finish_time_series: pd.Series) -> pd.Series:
        """Обработка даты редактирования объявления"""
        def format_finish_time(value):
            if pd.isna(value):
                return None
            
            try:
                # Если это строка
                if isinstance(value, str):
                    return value
                
                # Если это число (timestamp)
                if isinstance(value, (int, float)):
                    timestamp = float(value)
                    
                    # Проверяем, может быть это Unix timestamp в миллисекундах
                    if timestamp > 1000000000000:  # Миллисекунды
                        return datetime.fromtimestamp(timestamp/1000).strftime('%Y-%m-%d %H:%M:%S')
                    elif timestamp > 1000000000:  # Секунды
                        return datetime.fromtimestamp(timestamp).strftime('%Y-%m-%d %H:%M:%S')
                
                # Если это datetime объект
                if isinstance(value, (pd.Timestamp, datetime)):
                    return value.strftime('%Y-%m-%d %H:%M:%S')
                
                return str(value)
            except Exception:
                return str(value)
        
        return finish_time_series.apply(format_finish_time)
    
    def _process_date(self, date_series: pd.Series) -> pd.Series:
        """Обработка даты публикации"""
        def format_date(value):
            if pd.isna(value):
                return None
            
            try:
                # Если это строка, возвращаем как есть
                if isinstance(value, str):
                    return value
                
                # Если это datetime объект
                if isinstance(value, (pd.Timestamp, datetime)):
                    return value.strftime('%Y-%m-%d %H:%M:%S')
                
                return str(value)
            except Exception:
                return str(value)
        
        return date_series.apply(format_date)
    
    def _extract_trading_area_from_text(self, text: str) -> Optional[float]:
        """Извлечение торговой площади из текста"""
        if pd.isna(text):
            return None
        
        text_str = str(text).lower()
        
        patterns = [
            r'торгов[ая\s]*площ[а-я]*\s*[:=]?\s*(\d+[,.]?\d*)\s*м',
            r'торгов[ая\s]*зал[а\s]*\s*[:=]?\s*(\d+[,.]?\d*)\s*м',
            r'торговая\s*площадь\s*(\d+[,.]?\d*)\s*м',
            r'полезная\s*площадь\s*[:=]?\s*(\d+[,.]?\d*)\s*м',
            r'арендопригодная\s*площадь\s*[:=]?\s*(\d+[,.]?\d*)\s*м'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text_str)
            if match:
                try:
                    area_str = match.group(1).replace(',', '.')
                    return float(area_str)
                except (ValueError, AttributeError):
                    continue
        
        return None
    
    def _clean_numeric_value(self, value: Any) -> Optional[float]:
        """Очистка числового значения от нечисловых символов"""
        if pd.isna(value):
            return None
        
        try:
            if isinstance(value, (int, float)):
                return float(value)
            
            value_str = str(value)
            value_str = value_str.replace(' ', '').replace('\u00A0', '').replace('\xa0', '')
            value_str = re.sub(r'[^\d.,]', '', value_str)
            value_str = value_str.replace(',', '.')
            match = re.search(r'[\d.]+', value_str)
            if match:
                return float(match.group())
            
            return None
        except (ValueError, TypeError):
            return None
    
    def _clean_price_value(self, value: Any) -> Optional[float]:
        """Очистка значения цены"""
        cleaned = self._clean_numeric_value(value)
        if cleaned is not None and cleaned > 0:
            return cleaned
        return None
    
    def _clean_area_value(self, value: Any) -> Optional[float]:
        """Очистка значения площади"""
        cleaned = self._clean_numeric_value(value)
        if cleaned is not None and cleaned > 0:
            return cleaned
        return None
    
    def transform_to_common_format(self, df: pd.DataFrame, column_map: Dict) -> pd.DataFrame:
        """Преобразование данных Авито в общий формат"""
        result = super().transform_to_common_format(df, column_map)
        
        # 1. Очищаем числовые колонки
        numeric_columns = ['общая площадь', 'торговая площадь', 'цена всего', 'цена за 1 м2']
        
        for col in numeric_columns:
            if col in result.columns:
                if col in ['общая площадь', 'торговая площадь']:
                    result[col] = result[col].apply(self._clean_area_value)
                elif col in ['цена всего', 'цена за 1 м2']:
                    result[col] = result[col].apply(self._clean_price_value)
        
        # 2. Извлечение торговой площади из описания
        if 'торговая площадь' in result.columns:
            mask = result['торговая площадь'].isna()
            if mask.any():
                result.loc[mask, 'торговая площадь'] = df.loc[mask].apply(
                    lambda row: self._extract_trading_area_from_text(
                        str(row.get('item.description', '')) + 
                        str(row.get('item.descriptionHtml', '')) + 
                        str(row.get('item.title', ''))
                    ), 
                    axis=1
                )
        
        # 3. Рассчитываем цену за м2, если не указана
        if 'цена за 1 м2' in result.columns and 'общая площадь' in result.columns and 'цена всего' in result.columns:
            mask = (
                result['цена за 1 м2'].isna() & 
                result['общая площадь'].notna() & 
                result['цена всего'].notna() &
                (result['общая площадь'] > 0) & 
                (result['цена всего'] > 0)
            )
            if mask.any():
                result.loc[mask, 'цена за 1 м2'] = result.loc[mask, 'цена всего'] / result.loc[mask, 'общая площадь']
        
        # 4. Обработка этажа
        if 'этаж' in result.columns:
            result['этаж'] = result['этаж'].apply(normalize_floor)
        
        # 5. Обработка типа здания
        if 'тип здания' in result.columns:
            result['тип здания'] = result['тип здания'].apply(
                lambda x: self._normalize_building_type(x) if pd.notna(x) else None
            )
        
        # 6. Заменяем NaN на None
        for col in result.columns:
            result[col] = result[col].where(result[col].notna(), None)
        
        return result
    
    def _normalize_building_type(self, building_type: str) -> str:
        """Нормализация типа здания"""
        if pd.isna(building_type):
            return None
        
        building_lower = str(building_type).lower()
        
        type_mapping = {
            'административное': 'административное здание',
            'жилой дом': 'жилой дом',
            'жилое': 'жилой дом',
            'торговый центр': 'торговый центр',
            'торгов': 'торговый центр',
            'тц': 'торговый центр',
            'shopping': 'торговый центр',
            'офисное': 'офисное здание',
            'офис': 'офисное здание',
            'бизнес центр': 'бизнес-центр',
            'бц': 'бизнес-центр',
            'business': 'бизнес-центр',
            'промышленное': 'промышленное здание',
            'производственное': 'производственное здание',
            'складское': 'складское здание',
            'warehouse': 'складское здание',
            'отдельно стоящее': 'отдельно стоящее здание',
            'standalone': 'отдельно стоящее здание',
            'многоквартирный': 'многоквартирный дом',
            'мкд': 'многоквартирный дом',
            'здание': 'здание',
            'building': 'здание'
        }
        
        for key, value in type_mapping.items():
            if key in building_lower:
                return value
        
        return building_type