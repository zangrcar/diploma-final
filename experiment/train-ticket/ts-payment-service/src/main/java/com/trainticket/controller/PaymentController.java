package com.trainticket.controller;

import com.trainticket.entity.Money;
import com.trainticket.entity.Payment;
import com.trainticket.service.PaymentService;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpEntity;
import edu.fudan.common.util.Response;
import org.springframework.http.HttpHeaders;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;

import static org.springframework.http.ResponseEntity.ok;

/**
 * @author Chenjie
 * @date 2017/4/7
 */
@RestController
@RequestMapping("/api/v1/paymentservice")
public class PaymentController {

    @Autowired
    PaymentService service;

    @GetMapping(path = "/welcome")
    public String home() {
        return "Welcome to [ Payment Service ] !";
    }

    @PostMapping(path = "/payment")
    public ResponseEntity<Response<Void>> pay(@RequestBody Payment info, @RequestHeader HttpHeaders headers) {
        return ok(service.pay(info, headers));
    }

    @PostMapping(path = "/payment/money")
    public ResponseEntity<Response<Money>> addMoney(@RequestBody Payment info, @RequestHeader HttpHeaders headers) {
        return ok(service.addMoney(info, headers));
    }

    @GetMapping(path = "/payment")
    public ResponseEntity<Response<List<Payment>>> query(@RequestHeader HttpHeaders headers) {
        return ok(service.query(headers));
    }
}
