# Stock count contract

Stock counts are nonnegative integers. Zero is a valid count. The CLI accepts a
SKU and a decimal count. Invalid counts print `stock: invalid count` to stderr,
exit 2 and leave stdout empty. Successful output is exact compact JSON.
