"""Package initialization for the dj_ai_employee_main Django project.

Registers PyMySQL as a drop-in replacement for MySQLdb so Django's MySQL
database backend can operate without requiring the native mysqlclient library.
"""

import pymysql

# Shim MySQLdb with PyMySQL before Django initializes database backends.
pymysql.install_as_MySQLdb()
