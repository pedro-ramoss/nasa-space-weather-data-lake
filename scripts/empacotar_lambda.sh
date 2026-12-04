set -eu
cd "$(dirname "$0")/.."
rm -rf build
mkdir -p build/lambda
python -m pip install 'requests>=2.32,<3' -t build/lambda
cp -r src build/lambda/
find build/lambda -type d -name __pycache__ -prune -exec rm -rf {} +
(cd build/lambda && zip -qr ../lambda.zip .)
