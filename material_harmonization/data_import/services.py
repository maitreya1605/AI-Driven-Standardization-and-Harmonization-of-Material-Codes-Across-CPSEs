import os
from typing import Any, Dict, List
import pandas as pd
from django.db import transaction
from django.utils import timezone

from ai_engine.preprocessing import normalize_uom, preprocess_description
from ai_engine.specification_extractor import extract_specifications
from audit.services import log_audit_event
from materials.models import Material
from .models import ImportJob

DEFAULT_COLUMN_ALIASES: Dict[str, List[str]] = {
    'original_material_code': [
        'original_material_code', 'material code', 'material_code', 'item id', 'item_id', 'code', 'mat_code'
    ],
    'original_description': [
        'original_description', 'description', 'material name', 'material_name', 'desc', 'item_description'
    ],
    'unit_of_measurement': [
        'unit_of_measurement', 'unit', 'uom', 'local_uom', 'measurement_unit'
    ],
    'category': ['category', 'material_category', 'cat'],
    'subcategory': ['subcategory', 'sub_category', 'subcat'],
    'manufacturer': ['manufacturer', 'oem', 'brand', 'make'],
}


def _resolve_columns(df_columns: List[str], user_mapping: Dict[str, str]) -> Dict[str, str]:
    """
    Maps internal field names -> actual DataFrame column names.
    Supports explicit user_mapping (e.g. {'original_material_code': 'Item ID'})
    as well as automatic alias matching.
    """
    resolved: Dict[str, str] = {}
    lower_to_actual = {str(c).strip().lower(): str(c) for c in df_columns}

    for internal_field, aliases in DEFAULT_COLUMN_ALIASES.items():
        if user_mapping and internal_field in user_mapping:
            target_col = user_mapping[internal_field]
            if target_col in df_columns:
                resolved[internal_field] = target_col
                continue
            if str(target_col).strip().lower() in lower_to_actual:
                resolved[internal_field] = lower_to_actual[str(target_col).strip().lower()]
                continue

        for alias in aliases:
            if alias in lower_to_actual:
                resolved[internal_field] = lower_to_actual[alias]
                break

    return resolved


def process_import_job(job: ImportJob) -> ImportJob:
    """Reads CSV/Excel file using Pandas, validates rows, saves valid Materials, and logs errors."""
    job.status = ImportJob.Status.PROCESSING
    job.save(update_fields=['status'])

    errors: List[Dict[str, Any]] = []
    successful = 0
    failed = 0

    try:
        file_path = job.uploaded_file.path
        ext = os.path.splitext(file_path)[1].lower()
        if ext == '.csv':
            df = pd.read_csv(file_path, dtype=str).fillna('')
        elif ext in ('.xlsx', '.xls'):
            df = pd.read_excel(file_path, dtype=str).fillna('')
        else:
            raise ValueError(f'Unsupported file extension: {ext}')

        col_map = _resolve_columns(list(df.columns), job.column_mapping or {})
        if 'original_material_code' not in col_map or 'original_description' not in col_map:
            missing = [
                f for f in ('original_material_code', 'original_description') if f not in col_map
            ]
            raise ValueError(
                f"Missing required columns: {', '.join(missing)}. Found columns: {list(df.columns)}"
            )

        job.total_rows = len(df)
        existing_codes = set(
            Material.objects.filter(organization=job.organization).values_list(
                'original_material_code', flat=True
            )
        )
        seen_in_file = set()
        source_filename = os.path.basename(file_path)

        to_create: List[Material] = []
        for idx, row in df.iterrows():
            row_num = int(idx) + 2  # Account for 1-based header row
            code = str(row.get(col_map['original_material_code'], '')).strip()
            desc = str(row.get(col_map['original_description'], '')).strip()

            if not code:
                failed += 1
                errors.append({'row': row_num, 'code': code, 'error': 'Missing material code.'})
                continue
            if not desc:
                failed += 1
                errors.append({'row': row_num, 'code': code, 'error': 'Missing material description.'})
                continue
            if code in seen_in_file:
                failed += 1
                errors.append({'row': row_num, 'code': code, 'error': 'Duplicate material code in uploaded file.'})
                continue
            if code in existing_codes:
                failed += 1
                errors.append({'row': row_num, 'code': code, 'error': 'Material code already exists in organization.'})
                continue

            seen_in_file.add(code)
            uom = str(row.get(col_map.get('unit_of_measurement', ''), 'EA')).strip() or 'EA'
            category = str(row.get(col_map.get('category', ''), '')).strip()
            subcategory = str(row.get(col_map.get('subcategory', ''), '')).strip()
            manufacturer = str(row.get(col_map.get('manufacturer', ''), '')).strip()

            normalized = preprocess_description(desc)
            specs = extract_specifications(desc)
            if manufacturer and 'manufacturer' not in specs:
                specs['manufacturer'] = manufacturer

            to_create.append(
                Material(
                    organization=job.organization,
                    original_material_code=code,
                    original_description=desc,
                    normalized_description=normalized,
                    category=category,
                    subcategory=subcategory,
                    manufacturer=manufacturer,
                    technical_specifications=specs,
                    unit_of_measurement=normalize_uom(uom),
                    source_file=source_filename,
                )
            )
            successful += 1

        with transaction.atomic():
            if to_create:
                Material.objects.bulk_create(to_create, batch_size=500)
            job.successful_rows = successful
            job.failed_rows = failed
            job.error_report = errors
            job.status = ImportJob.Status.COMPLETED
            job.completed_at = timezone.now()
            job.save()

            log_audit_event(
                user=job.created_by,
                action='IMPORT_COMPLETED',
                entity_type='ImportJob',
                entity_id=job.id,
                new_values={
                    'organization': job.organization_id,
                    'total_rows': job.total_rows,
                    'successful_rows': successful,
                    'failed_rows': failed,
                },
            )
    except Exception as exc:
        job.status = ImportJob.Status.FAILED
        job.failed_rows = job.total_rows
        job.error_report = [{'row': 0, 'code': '', 'error': str(exc)}]
        job.completed_at = timezone.now()
        job.save()

    return job

