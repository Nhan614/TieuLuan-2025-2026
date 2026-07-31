package com.lastmile;

import io.quarkus.runtime.Quarkus;
import io.quarkus.runtime.annotations.QuarkusMain;
import java.util.TimeZone;

@QuarkusMain
public class Main {
    public static void main(String... args) {
        // Fix lỗi timezone "Asia/Saigon" của PostgreSQL JDBC trên Windows
        TimeZone.setDefault(TimeZone.getTimeZone("Asia/Ho_Chi_Minh"));
        
        System.out.println("Starting Quarkus Application...");
        Quarkus.run(args);
    }
}
