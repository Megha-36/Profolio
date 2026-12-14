import os


class StorageService:
    def __init__(self):
        self.bucket = os.environ.get('S3_BUCKET')
        self.prefix = os.environ.get('S3_PREFIX', 'cnp-export')

    def save(self, local_path, key):
        if not self.bucket:
            return local_path
        try:
            import boto3
        except ImportError as exc:
            raise RuntimeError('boto3 is required when S3_BUCKET is configured.') from exc

        s3 = boto3.client(
            's3',
            region_name=os.environ.get('AWS_REGION') or None,
        )
        s3.upload_file(local_path, self.bucket, f"{self.prefix}/{key}")
        os.remove(local_path)
        return f"s3://{self.bucket}/{self.prefix}/{key}"

    def download_url(self, stored_path, expires=300):
        if not stored_path.startswith('s3://'):
            return None
        try:
            import boto3
        except ImportError as exc:
            raise RuntimeError('boto3 is required for S3 downloads.') from exc
        parts = stored_path[5:].split('/', 1)
        if len(parts) != 2:
            raise RuntimeError('Invalid S3 object path.')
        s3 = boto3.client(
            's3',
            region_name=os.environ.get('AWS_REGION') or None,
        )
        return s3.generate_presigned_url(
            'get_object',
            Params={'Bucket': parts[0], 'Key': parts[1]},
            ExpiresIn=expires,
        )


storage = StorageService()
