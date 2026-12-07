import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { environment } from '../../../../environments/environment';
import { toParams } from '../../../core/http-params';
import { Receipt } from '../../../models';
@Injectable({ providedIn: 'root' })
export class ReceiptService {
  private http = inject(HttpClient); private u = `${environment.apiUrl}/receipts`;
  /** paid = mes paiements (payeur) · received = paiements reçus (propriétaire) */
  list(box?: 'paid' | 'received'): Observable<Receipt[]> { return this.http.get<Receipt[]>(this.u, { params: toParams({ box }) }); }
  get(id: number): Observable<Receipt> { return this.http.get<Receipt>(`${this.u}/${id}`); }
}
