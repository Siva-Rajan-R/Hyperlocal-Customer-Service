from enum import Enum



class CustomerPaymentTermsEnums(str,Enum):
    SEVEN_DAYS="7_DAYS"    
    FIFTEEN_DAYS="14_DAYS"
    THIRTY_DAYS="30_DAYS"
    ONE_HUNDRED_EIGHTY_DAYS="180_DAYS"

    

class CustomerOutstandingAddEnums(str,Enum):
    INCREMENT="INCREMENT"
    DECREMENT="DECREMENT"
    DIRECT="DIRECT"

class CustomerCreditHistoryEnums(str,Enum):
    SALES="SALES"
    UPDATED="UPDATED"

class CustomerOutstandingClearedPaymentMethods(str,Enum):
    UPI="UPI"
    CASH="CASH"
    CARD="CARD"
    BANK="BANK"
    RETURN="RETURN"
    EXCHANGE="EXCHANGE"
    ON_CREDIT="ON_CREDIT"

class PaymentMethodsEnums(str,Enum):
    UPI="UPI"
    CASH="CASH"
    CARD="CARD"
    BANK="BANK"
    RETURN="RETURN"
    EXCHANGE="EXCHANGE"
    ON_CREDIT="ON_CREDIT"

class StatsUpdateType(str, Enum):
    INCR = "incr"
    DECR = "decr"