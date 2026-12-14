from PyQt6.QtWidgets import QDialog
from PyQt6 import uic
from pathlib import Path
from datetime import date
from cs_ia_AR.Scripts.receipt import date_check, STATUSES
from cs_ia_AR.Scripts.search import SORT_OPTIONS

ALL = "All" # used for combo box, means receipt filters are off

class FiltersDialog(QDialog):
    def __init__(self, merchants, categories, filters, sort_order): # initialize dialog with current filters and sort order
        super().__init__() # run the constructor so the window is set up
        
        uic.loadUi(Path(__file__).parent.parent / "ui" / "filters.ui", self) # load the ui
        

        # add All to filter combo boxes
        self.merchantCMB.addItem(ALL)
        self.categoryCMB.addItem(ALL)
        self.warrantyCMB.addItem(ALL)
        self.returnCMB.addItem(ALL)

        # add merchants and categories
        self.merchantCMB.addItems(merchants)
        self.categoryCMB.addItems(categories)
        # add warranty and return statuses
        self.warrantyCMB.addItems(STATUSES)
        self.returnCMB.addItems(STATUSES)

        self.sortCMB.addItems(SORT_OPTIONS) # add sort options

        # show current filters
        self.merchantCMB.setCurrentText(filters.get("merchant") or ALL)
        self.categoryCMB.setCurrentText(filters.get("category") or ALL)
        self.warrantyCMB.setCurrentText(filters.get("warranty_status") or ALL)
        self.returnCMB.setCurrentText(filters.get("return_status") or ALL)

        self.sortCMB.setCurrentText(sort_order) # select current sort order

        # place current dates in date text fields
        self.date_fromTXT.setText(filters.get("date_from") or "")
        self.date_untilTXT.setText(filters.get("date_until") or "")

        self.errorLBL.setText("") # make sure error label is empty

        self.applyBTN.clicked.connect(self.apply) # apply filters when applyBTN is clicked
        self.clearBTN.clicked.connect(self.clear) # clear filters when clearBTN is clicked
        self.cancelBTN.clicked.connect(self.reject) # close dialog when cancelBTN clicked (status rejected)

        self.filters = filters # store current filters
        self.sort_order = sort_order # store current sort order

    def combo_value(self, combo):
        if combo.currentText() == ALL:
            return None # None means filter is off
        else:
            return combo.currentText() # return selected option

    def date_value(self, line_edit, field_name):
        text = line_edit.text().strip() # remove spaces from date
        if not text:
            return None # no date specified

        return date_check(text, field_name, date.max) # allow future dates when filtering

    def clear(self):
        # reset filters to All
        self.merchantCMB.setCurrentIndex(0)
        self.categoryCMB.setCurrentIndex(0)
        self.warrantyCMB.setCurrentIndex(0)
        self.returnCMB.setCurrentIndex(0)
        self.sortCMB.setCurrentIndex(0) # reset to default sort order

        # clear date text fields
        self.date_fromTXT.setText("")
        self.date_untilTXT.setText("")

        self.errorLBL.setText("")

    def apply(self):
        self.errorLBL.setText("") # clear previous error message

        try:
            date_from = self.date_value(self.date_fromTXT, "From date") # validate from date
            date_until = self.date_value(self.date_untilTXT, "Until date") # validate until date
        except ValueError as error: # catch invalid date
            self.errorLBL.setText(str(error)) # show error message in errorLBL
            return # let user fix the error

        if (date_from and date_until) and (date_from > date_until): # check if from date is after until date
            self.errorLBL.setText("Date from cannot be after date until.")
            return

        # store selected filters
        self.filters = {
            "merchant": self.combo_value(self.merchantCMB),
            "category": self.combo_value(self.categoryCMB),
            "warranty_status": self.combo_value(self.warrantyCMB),
            "return_status": self.combo_value(self.returnCMB),
            "date_from": date_from,
            "date_until": date_until,
        }

        self.sort_order = self.sortCMB.currentText() # store selected sort order
        self.accept() # close dialog