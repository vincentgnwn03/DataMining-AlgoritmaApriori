import os

import pandas as pd
from django.conf import settings
from django.contrib.auth import authenticate
from django.contrib.auth import login
from django.contrib.auth import login as auth_login
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.http import HttpResponse, HttpResponseRedirect
from django.shortcuts import (  # type: ignore; type: ignore # Import get_object_or_404
    HttpResponse, get_object_or_404, redirect, render)
from django.urls import reverse
from TugasAkhirApp.forms import (ProfileUpdateForm, UserForm,
                                 UserProfileInfoForm, UserUpdateForm)

from .forms import UploadFileForm, UserForm, UserProfileInfoForm
from .models import AprioriProcess, Dataset, Profile


def login(request):
    return render(request, 'login.html')

from django.shortcuts import render
from TugasAkhirApp.models import AprioriProcess, AssociationRule, Transaksi


def dashboard(request):
    total_transaksi = Transaksi.objects.count()
    total_processes = AprioriProcess.objects.count()

    last_process = AprioriProcess.objects.order_by('-id').first()

    if last_process:
        total_rules = AssociationRule.objects.filter(apriori_process=last_process).count()
    else:
        total_rules = 0

    return render(request, 'dashboard.html', {
        'total_transaksi': total_transaksi,
        'total_processes': total_processes,
        'total_rules': total_rules,
    })

def user_login(request):
    if request.method == 'POST':
        username = request.POST.get("username")
        password = request.POST.get("password")
        user = authenticate(request, username=username, password=password)
        if user:
            if user.is_active:
                auth_login(request, user)
                return HttpResponseRedirect(reverse("TugasAkhirApp:dashboard"))
            else:
                return HttpResponse("Account not active")
        else:
            messages.error(request, "Username atau password salah.")
    return render(request, 'login.html')

@login_required
def user_logout(request):
    logout(request)
    return HttpResponseRedirect(reverse("login"))

@login_required
def profile(request):
    try:
        profile = request.user.profile
    except Profile.DoesNotExist:
        profile = Profile.objects.create(user=request.user)

    if request.method == 'POST':
        u_form = UserUpdateForm(request.POST, instance=request.user)
        p_form = ProfileUpdateForm(request.POST, request.FILES, instance=profile)
        if u_form.is_valid() and p_form.is_valid():
            u_form.save()
            p_form.save()
            return redirect('profile')
    else:
        u_form = UserUpdateForm(instance=request.user)
        p_form = ProfileUpdateForm(instance=profile)

    context = {
        'u_form': u_form,
        'p_form': p_form
    }

    return render(request, 'profile.html', context)

import os

import pandas as pd
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import redirect, render

from .models import Dataset


@login_required
def importdata(request):
    df = None
    columns = None
    error = None
    success_message = None

    # Hapus data jika tombol hapus ditekan
    if request.method == 'POST' and 'delete_data' in request.POST:
        try:
            # Hapus semua dataset atau hanya yang terakhir
            datasets_to_delete = Dataset.objects.all()  # Atau gunakan Dataset.objects.filter(user=request.user) jika ada field user
            
            for dataset in datasets_to_delete:
                # Hapus file dari sistem jika ada
                if dataset.file and os.path.exists(dataset.file.path):
                    os.remove(dataset.file.path)
                    print(f"File {dataset.file.path} berhasil dihapus dari sistem")
                
                # Hapus entri dari database
                dataset.delete()
                print(f" Dataset {dataset.id} berhasil dihapus dari database")
            
            # Hapus juga data transaksi terkait jika ada
            from .models import Transaksi
            Transaksi.objects.all().delete()
            print(" Data transaksi berhasil dihapus")
            
            # Hapus session data jika ada
            if 'transactions' in request.session:
                del request.session['transactions']
                print(" Session data berhasil dihapus")
            
            success_message = "Data berhasil dihapus!"
            
        except Exception as e:
            error = f"Gagal menghapus data: {str(e)}"
            print(f"Error saat menghapus data: {e}")

    # Upload file baru
    elif request.method == 'POST' and 'dataset_file' in request.FILES:
        file = request.FILES['dataset_file']
        
        try:
            # Hapus dataset lama sebelum upload yang baru (opsional)
            old_datasets = Dataset.objects.all()
            for old_dataset in old_datasets:
                if old_dataset.file and os.path.exists(old_dataset.file.path):
                    os.remove(old_dataset.file.path)
                old_dataset.delete()
            
            # Simpan file baru
            dataset = Dataset.objects.create(file=file, user=request.user)
            print(f"File {file.name} berhasil diupload")

            file_path = dataset.file.path
            if file.name.endswith('.csv'):
                df = pd.read_csv(file_path)
            elif file.name.endswith('.xls') or file.name.endswith('.xlsx'):
                df = pd.read_excel(file_path)
            else:
                error = "Format file tidak didukung. Harus .csv, .xls, atau .xlsx"
                
        except Exception as e:
            error = f"Gagal membaca file: {str(e)}"
            print(f"❌ Error saat upload: {e}")

    # Jika tidak ada upload baru, ambil file terakhir dari database
    if df is None and not error and not success_message:
        last_uploaded = Dataset.objects.last()
        if last_uploaded:
            try:
                file_path = last_uploaded.file.path
                if os.path.exists(file_path):
                    if file_path.endswith('.csv'):
                        df = pd.read_csv(file_path)
                    elif file_path.endswith('.xls') or file_path.endswith('.xlsx'):
                        df = pd.read_excel(file_path)
                else:
                    error = "File tidak ditemukan di sistem"
            except Exception as e:
                error = f"Gagal membaca file: {str(e)}"

    # Bersihkan dataframe dan paginasi
    if df is not None:
        try:
            df_clean = df.fillna('')
            df_clean = df_clean.astype(str)

            paginator = Paginator(df_clean.values.tolist(), 10)
            page_number = request.GET.get('page')
            page_obj = paginator.get_page(page_number)

            columns = df_clean.columns.tolist()

            return render(request, 'importdata.html', {
                'df': page_obj,
                'columns': columns,
                'error': error,
                'success_message': success_message,
            })

        except Exception as e:
            error = f"Error saat memproses data: {str(e)}"

    # Render halaman (termasuk saat data berhasil dihapus)
    return render(request, 'importdata.html', {
        'df': None,
        'columns': None,
        'error': error,
        'success_message': success_message,
    })

import pandas as pd
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import render

from .models import Dataset, Transaksi


@login_required
def preprocessing(request):
    error = None

    if request.method == 'POST':
        last_dataset = Dataset.objects.last()
        if not last_dataset:
            error = "Dataset belum diupload."
            return render(request, 'preprocessing.html', {'error': error})

        try:
            path = last_dataset.file.path
            if path.endswith('.csv'):
                df = pd.read_csv(path)
            elif path.endswith('.xls') or path.endswith('.xlsx'):
                df = pd.read_excel(path)
            else:
                error = "Format file tidak didukung."
                return render(request, 'preprocessing.html', {'error': error})

            # Hapus kolom tidak penting
            for kolom in ['No', 'ID', 'Merk Mobil', 'Type Mobil','Harga']:
                if kolom in df.columns:
                    df.drop(columns=[kolom], inplace=True)

            # Validasi kolom wajib
            if 'Tanggal' not in df.columns or 'Jenis Jasa Perbaikan' not in df.columns:
                error = "File harus memiliki kolom 'Tanggal' dan 'Jenis Jasa Perbaikan'."
                return render(request, 'preprocessing.html', {'error': error})

            # Hapus data lama
            Transaksi.objects.all().delete()

            # Proses baris demi baris
            for index, row in df.iterrows():
                try:
                    tanggal = pd.to_datetime(str(row['Tanggal']), errors='coerce')
                    if pd.isnull(tanggal):
                        continue
                    tanggal_str = tanggal.strftime('%Y-%m-%d')

                    jasa = [x.strip() for x in str(row['Jenis Jasa Perbaikan']).split(',') if x.strip()]
                    if not jasa:
                        continue

                    Transaksi.objects.create(
                        tanggal=tanggal_str,
                        jasa=', '.join(jasa),
                        dataset=last_dataset
                    )

                except Exception as e:
                    print(f"Baris {index} error: {e}")
                    continue

        except Exception as e:
            error = f"Gagal memproses file: {e}"

    # Ambil data dari database langsung
    transactions = Transaksi.objects.all().order_by('tanggal')

    # Paginasi
    paginator = Paginator(transactions, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'preprocessing.html', {
        'transactions': page_obj,
        'error': error
    })

import itertools
from datetime import datetime

from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from .models import (AprioriProcess, AssociationRule, CandidateItemset,
                     ConfidenceRule, Dataset, FrequentItemset, Transaksi)


@login_required
def apriori(request):
    error = None
    transactions = []

    if request.method == 'POST':
        # Ambil parameter dari form
        start_date_str = request.POST.get('start_date')
        end_date_str = request.POST.get('end_date')

        try:
            start_date = datetime.strptime(start_date_str, "%Y-%m-%d").date()
            end_date = datetime.strptime(end_date_str, "%Y-%m-%d").date()
        except ValueError:
            return render(request, 'apriori.html', {'error': "Format tanggal tidak valid."})

        min_support = float(request.POST.get('min_support', 50)) / 100
        min_confidence = float(request.POST.get('min_confidence', 50)) / 100
    

        # Ambil transaksi
        transaksi_qs = Transaksi.objects.filter(tanggal__range=(start_date, end_date))
        for trx in transaksi_qs:
            items = [x.strip() for x in trx.jasa.split(',') if x.strip()]
            if items:
                transactions.append(items)

        if not transactions:
            return render(request, 'apriori.html', {'error': "Tidak Ada Data Transaksi"})

        total_transactions = len(transactions)

        # Simpan proses Apriori
        process = AprioriProcess.objects.create(
            start_date=start_date,
            end_date=end_date,
            min_support=min_support,
            min_confidence=min_confidence,

        )

        itemset = {}
        support_dict = {}
        all_items = []  # Untuk menyimpan urutan item

        # Inisialisasi 1-itemset dan simpan urutan item
        for trx in transactions:
            for item in trx:
                if item not in all_items:
                    all_items.append(item)
                key = frozenset([item])
                itemset[key] = itemset.get(key, 0) + 1

        k = 1

        while itemset:
            frequent = {}

            # Simpan candidate itemset dalam urutan yang konsisten
            for key, count in itemset.items():
                support = count / total_transactions
                support_dict[key] = support

                # Urutkan itemset untuk konsistensi tampilan
                sorted_itemset = sorted(list(key), key=lambda x: all_items.index(x) if x in all_items else 999)

                CandidateItemset.objects.create(
                    apriori_process=process,
                    level=k,
                    itemset=sorted_itemset,
                    count=count,
                    support=support,
                    valid=support >= min_support
                )

                if support >= min_support:
                    frequent[key] = count

            if not frequent:
                break

            for key, count in frequent.items():
                support = count / total_transactions
                
                # Urutkan itemset untuk konsistensi tampilan
                sorted_itemset = sorted(list(key), key=lambda x: all_items.index(x) if x in all_items else 999)
                
                FrequentItemset.objects.create(
                    apriori_process=process,
                    level=k,
                    itemset=sorted_itemset,
                    count=count,
                    support=support
                )

            current_frequent = list(frequent.keys())
            k += 1

            #  Generate kandidat kombinasi baru dengan urutan yang benar
            candidate = []
            
            if k == 2:
                # Untuk level 2, ambil frequent items dalam urutan yang benar
                frequent_items = []
                
                # Dapatkan item dari frequent itemset dengan urutan yang konsisten
                for item in all_items:  # Gunakan urutan dari all_items
                    if frozenset([item]) in frequent:
                        frequent_items.append(item)
                
                # Generate kombinasi 2-itemset secara berurutan
                for i in range(len(frequent_items)):
                    for j in range(i + 1, len(frequent_items)):
                        new_candidate = frozenset([frequent_items[i], frequent_items[j]])
                        candidate.append(new_candidate)
                        
            else:
                # Untuk level k > 2, gunakan join operation yang benar
                current_frequent_sorted = [sorted(list(fs)) for fs in current_frequent]
                
                for i in range(len(current_frequent_sorted)):
                    for j in range(i + 1, len(current_frequent_sorted)):
                        itemset1 = current_frequent_sorted[i]
                        itemset2 = current_frequent_sorted[j]
                        
                        # Periksa apakah k-2 item pertama sama (join condition)
                        if itemset1[:-1] == itemset2[:-1]:
                            # Gabungkan untuk membuat kandidat k-itemset
                            new_candidate = frozenset(itemset1 + [itemset2[-1]])
                            
                            # Pruning: periksa apakah semua (k-1)-subset ada di frequent itemset
                            valid_candidate = True
                            for item in new_candidate:
                                subset = new_candidate - frozenset([item])
                                if subset not in current_frequent:
                                    valid_candidate = False
                                    break
                            
                            if valid_candidate and new_candidate not in candidate:
                                candidate.append(new_candidate)

            # Hitung support kandidat baru
            itemset = {}
            for c in candidate:
                count = sum(1 for trx in transactions if c.issubset(set(trx)))
                if count > 0:
                    itemset[c] = count
                    support_dict[c] = count / total_transactions

        #Aturan asosiasi dengan urutan yang konsisten
        for freq in FrequentItemset.objects.filter(apriori_process=process):
            itemset = frozenset(freq.itemset)
            if len(itemset) < 2:
                continue

            # Convert frozenset ke list yang terurut berdasarkan all_items
            itemset_list = sorted(list(itemset), key=lambda x: all_items.index(x) if x in all_items else 999)
            itemset = frozenset(itemset_list)  # Convert kembali ke frozenset untuk consistency

            # Generate semua kemungkinan antecedent dengan mempertahankan urutan
            for r in range(1, len(itemset)):
                for antecedent_combo in itertools.combinations(itemset_list, r):  # Gunakan itemset_list yang sudah terurut
                    antecedent = frozenset(antecedent_combo)
                    consequent = itemset - antecedent
                    
                    if not consequent:
                        continue

                    # Konversi ke list terurut untuk penyimpanan
                    antecedent_list = sorted(list(antecedent), key=lambda x: all_items.index(x) if x in all_items else 999)
                    consequent_list = sorted(list(consequent), key=lambda x: all_items.index(x) if x in all_items else 999)

                    support_itemset = support_dict.get(itemset, 0)
                    support_antecedent = support_dict.get(antecedent, 0)
                    support_consequent = support_dict.get(consequent, 0)

                    if support_antecedent == 0 or support_consequent == 0:
                        continue

                    confidence = support_itemset / support_antecedent
                    benchmark = support_consequent
                    lift = confidence / benchmark

                    # Simpan ke ConfidenceRule dengan urutan yang benar
                    ConfidenceRule.objects.create(
                        apriori_process=process,
                        antecedent=antecedent_list,  # Gunakan list yang sudah terurut
                        consequent=consequent_list,  # Gunakan list yang sudah terurut
                        support_union=support_itemset,
                        support_antecedent=support_antecedent,
                        confidence=confidence,
                        lift=lift,
                        level=len(itemset)
                    )

                    # Simpan ke AssociationRule jika memenuhi threshold confidence
                    if confidence >= min_confidence:
                        analisa = (
                            f"Jika konsumen melakukan {', '.join(antecedent_list)}, "
                            f"maka kemungkinan besar juga akan melakukan {', '.join(consequent_list)}."
                        )

                        AssociationRule.objects.create(
                            apriori_process=process,
                            antecedent=antecedent_list,  # Gunakan list yang sudah terurut
                            consequent=consequent_list,  # Gunakan list yang sudah terurut
                            support=support_itemset,
                            confidence=confidence,
                            lift=lift,
                            korelasi_rule="Positif" if lift > 1 else "Negatif",
                            analisa=analisa
                        )

        # Format hasil untuk template
        candidate_levels = process.candidate_itemsets.all().order_by('level')
        frequent_levels = process.frequent_itemsets.all().order_by('level')

        confidence_rules = [
            {
                'antecedent': rule.antecedent,
                'consequent': rule.consequent,
                'support_union': f"{rule.support_union * 100:.3f}",
                'support_antecedent': f"{rule.support_antecedent * 100:.3f}",
                'confidence': f"{rule.confidence * 100:.3f}",
                'lift': f"{rule.lift:.3f}",
                'level': rule.level,
                'passed': rule.confidence >= min_confidence 
            } for rule in process.confidence_rules.all().order_by('level')
        ]

        association_rules = [
            {
                'antecedent': rule.antecedent,
                'consequent': rule.consequent,
                'support': f"{rule.support * 100:.3f}",
                'confidence': f"{rule.confidence * 100:.3f}",
                'lift': f"{rule.lift:.3f}",
                'korelasi_rule': rule.korelasi_rule,
                'analisa': rule.analisa
                
            } for rule in process.association_rules.all()
        ]

        combined_levels = []
        max_level = max(
            candidate_levels.last().level if candidate_levels else 0,
            frequent_levels.last().level if frequent_levels else 0
        )

        for i in range(1, max_level + 1):
            c_items = candidate_levels.filter(level=i)
            f_items = frequent_levels.filter(level=i)

            if c_items.exists():
                combined_levels.append({
                    'type': 'Candidate',
                    'level': i,
                    'data': [
                        {
                            'itemset': item.itemset,
                            'count': item.count,
                            'support': f"{item.support * 100:.3f}",
                            'valid': item.valid
                        } for item in c_items
                    ]
                })

            if f_items.exists():
                combined_levels.append({
                    'type': 'Frequent',
                    'level': i,
                    'data': [
                        {
                            'itemset': item.itemset,
                            'count': item.count,
                            'support': f"{item.support * 100:.3f}"
                        } for item in f_items
                    ]
                })

        return render(request, 'apriori.html', {
            'error' : error,
            'combined_levels': combined_levels,
            'confidence_rules': confidence_rules,
            'association_rules': association_rules,
            'start_date': process.start_date,
            'end_date': process.end_date,
            'min_support': int(process.min_support * 100),
            'min_confidence': int(process.min_confidence * 100),
            'total_transactions': total_transactions
        })

    return render(request, 'apriori.html', {'error': error})

@login_required
def hasil_apriori(request):  # untuk menampilkan semua proses
    processes = AprioriProcess.objects.all().order_by('-created_at')
    return render(request, 'hasil.html', {'processes': processes})


@login_required
def detail_hasil_apriori(request, process_id):  # untuk menampilkan 1 proses
    process = get_object_or_404(AprioriProcess, id=process_id)
    
    candidate_levels = process.candidate_itemsets.all().order_by('level')
    frequent_levels = process.frequent_itemsets.all().order_by('level')

    # Format confidence rules sama seperti di fungsi apriori
    confidence_rules = [
        {
            'antecedent': rule.antecedent,
            'consequent': rule.consequent,
            'support_union': f"{rule.support_union * 100:.3f}",
            'support_antecedent': f"{rule.support_antecedent * 100:.3f}",
            'confidence': f"{rule.confidence * 100:.3f}",
            'lift': f"{rule.lift:.3f}",
            'level': rule.level
        } for rule in process.confidence_rules.all().order_by('level')
    ]

    # Format association rules sama seperti di fungsi apriori
    association_rules = [
        {
            'antecedent': rule.antecedent,
            'consequent': rule.consequent,
            'support': f"{rule.support * 100:.3f}",
            'confidence': f"{rule.confidence * 100:.3f}",
            'lift': f"{rule.lift:.3f}",
            'korelasi_rule': rule.korelasi_rule,
            'analisa': rule.analisa
        } for rule in process.association_rules.all()
    ]

    combined_levels = []
    max_level = max(
        candidate_levels.last().level if candidate_levels else 0,
        frequent_levels.last().level if frequent_levels else 0
    )

    for i in range(1, max_level + 1):
        c_items = candidate_levels.filter(level=i)
        f_items = frequent_levels.filter(level=i)

        if c_items.exists():
            combined_levels.append({
                'type': 'Candidate',
                'level': i,
                'data': [
                    {
                        'itemset': item.itemset,
                        'count': item.count,
                        'support': f"{item.support * 100:.3f}",
                        'valid': item.valid
                    } for item in c_items
                ]
            })

        if f_items.exists():
            combined_levels.append({
                'type': 'Frequent',
                'level': i,
                'data': [
                    {
                        'itemset': item.itemset,
                        'count': item.count,
                        'support': f"{item.support * 100:.3f}"
                    } for item in f_items
                ]
            })

    return render(request, 'hasil.html', {
        'process': process,
        'combined_levels': combined_levels,
        'confidence_rules': confidence_rules,
        'association_rules': association_rules,
        'start_date': process.start_date,
        'end_date': process.end_date,
        'min_support': int(process.min_support * 100),
        'min_confidence': int(process.min_confidence * 100),
        'total_transactions': Transaksi.objects.filter(
            tanggal__range=(process.start_date, process.end_date)
        ).count(),
        'auto_print': request.GET.get('print') == 'true',
        'view_mode': True
    })
from django.contrib import messages
from django.shortcuts import redirect


@login_required
def hapus_proses(request, process_id):
    try:
        process = AprioriProcess.objects.get(id=process_id)
        process.delete()
        messages.success(request, "Proses Apriori berhasil dihapus.")
    except AprioriProcess.DoesNotExist:
        messages.error(request, "Proses tidak ditemukan.")
    return redirect('TugasAkhirApp:hasil_apriori')
