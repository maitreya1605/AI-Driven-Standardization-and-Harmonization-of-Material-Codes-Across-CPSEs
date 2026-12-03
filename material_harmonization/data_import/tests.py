import io
import json
import pandas as pd
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework import status
from rest_framework.test import APITestCase
from organizations.models import Organization

User = get_user_model()


class DataImportTests(APITestCase):
    def setUp(self):
        self.org = Organization.objects.create(name='CPSE B', organization_code='CPSE_B')
        self.user = User.objects.create_user(
            username='imp_user', password='Password123!', organization=self.org, role=User.Role.OFFICER
        )
        self.client.force_authenticate(user=self.user)

    def test_csv_import_with_column_mapping_and_error_report(self):
        csv_content = (
            "Item ID,Material Name,UOM,Category\n"
            "BOLT102,SS HEX BOLT 10 MM X 50 MM,PCS,Fasteners\n"
            ",Missing Code Item,EA,Fasteners\n"
            "BOLT102,Duplicate Code Item,EA,Fasteners\n"
        ).encode('utf-8')
        upload = SimpleUploadedFile('cpse_b.csv', csv_content, content_type='text/csv')

        res = self.client.post(
            '/api/v1/import/upload/',
            {
                'organization': self.org.id,
                'file': upload,
                'column_mapping': json.dumps({
                    'original_material_code': 'Item ID',
                    'original_description': 'Material Name',
                    'unit_of_measurement': 'UOM',
                }),
            },
            format='multipart',
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data['status'], 'COMPLETED')
        self.assertEqual(res.data['total_rows'], 3)
        self.assertEqual(res.data['successful_rows'], 1)
        self.assertEqual(res.data['failed_rows'], 2)

        err_res = self.client.get(f"/api/v1/import/jobs/{res.data['id']}/errors/")
        self.assertEqual(err_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(err_res.data['errors']), 2)

    def test_excel_import(self):
        df = pd.DataFrame([
            {'Original Code': 'ST009', 'Item Description': 'Stainless Steel Bolt Grade 304 M10x50', 'Measurement Unit': 'EA', 'Category': 'Fasteners'}
        ])
        buf = io.BytesIO()
        df.to_excel(buf, index=False)
        buf.seek(0)
        upload = SimpleUploadedFile(
            'cpse_c.xlsx',
            buf.read(),
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        )
        res = self.client.post(
            '/api/v1/import/upload/',
            {
                'organization': self.org.id,
                'file': upload,
                'column_mapping': json.dumps({
                    'original_material_code': 'Original Code',
                    'original_description': 'Item Description',
                    'unit_of_measurement': 'Measurement Unit',
                }),
            },
            format='multipart',
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data['successful_rows'], 1)
