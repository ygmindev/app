run rp --app=lib_quant --pathname=examples/market_data_collection.py

run rp --app=lib_quant --patterns="examples/**/*.py"

run rp --app=service_job --pathname="-m service_job.data" --no-interactive
