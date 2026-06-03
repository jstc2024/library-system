from django.contrib import admin
from .models import Student, Book, Transaction, Admin, UserProfile, BorrowRequest

admin.site.register(Student)
admin.site.register(Book)
admin.site.register(Transaction)
admin.site.register(Admin)
admin.site.register(UserProfile)
admin.site.register(BorrowRequest)

