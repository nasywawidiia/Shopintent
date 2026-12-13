
import numpy as np
import pandas as pd

KOLOM_KODE = ['OperatingSystems', 'Browser', 'Region', 'TrafficType']

def tambah_fitur(df):
    d = df.copy()
    d['Weekend'] = d['Weekend'].astype(int)
    d[KOLOM_KODE] = d[KOLOM_KODE].astype(str)
    d['Month'] = d['Month'].replace({'June': 'Jun'})
    d['Total_Pages'] = d['Administrative'] + d['Informational'] + d['ProductRelated']
    d['Total_Duration'] = (d['Administrative_Duration'] + d['Informational_Duration']
                           + d['ProductRelated_Duration'])
    d['Avg_Time_per_Page'] = np.where(d['Total_Pages'] > 0,
                                      d['Total_Duration'] / d['Total_Pages'], 0)
    d['ProductRelated_Ratio'] = np.where(d['Total_Pages'] > 0,
                                         d['ProductRelated'] / d['Total_Pages'], 0)
    d['Is_Near_SpecialDay'] = (d['SpecialDay'] > 0).astype(int)
    d['Has_Informational'] = (d['Informational'] > 0).astype(int)
    return d
