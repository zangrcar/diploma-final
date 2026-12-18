package com.trainticket.service;

import com.trainticket.entity.Money;
import com.trainticket.entity.Payment;
import edu.fudan.common.util.Response;
import org.springframework.http.HttpHeaders;

import java.util.List;

/**
 * @author Chenjie
 * @date 2017/4/3
 */
public interface PaymentService {

    Response<Void> pay(Payment info, HttpHeaders headers);

    Response<Money> addMoney(Payment info, HttpHeaders headers);

    Response<List<Payment>> query(HttpHeaders headers);

    void initPayment(Payment payment,HttpHeaders headers);

}
